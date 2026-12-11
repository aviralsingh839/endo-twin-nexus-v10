"""Real CDC NHANES Metabolic Complication Screener (Zero Synthetic Labels, V12.0).

Trains and evaluates calibrated non-invasive screening models for real lab-verified
metabolic complications using the public CDC NHANES 2017–2018 reproductive-age female
cohort (ages 18–45, `RIAGENDR == 2`), strictly from locally cached `.xpt` files:

- Target 1: **Lab-Verified Insulin Resistance** (`HOMA-IR = (LBXGLU * LBXIN) / 405 >= 2.5`)
- Target 2: **Lab-Verified Prediabetes / Dysglycemia** (`HbA1c (LBXGH) >= 5.7%`)

Non-Invasive Screening Features ONLY (zero leakage of glucose, insulin, or HbA1c):
- `age_yrs` (`RIDAGEYR`), `bmi` (`BMXBMI`), `waist_cm` (`BMXWAIST`),
  `whr` (`BMXWAIST / BMXHIP`), `sbp_mmhg` (`BPXSY1`), `dbp_mmhg` (`BPXDI1`),
  `pulse_bpm` (`BPXPLS`), `bmi_x_whr`, `pulse_pressure`.

Strict Honesty Rules:
- ZERO synthetic fallback: if NHANES `.xpt` files are not cached locally, skips
  gracefully and returns `{"status": "SKIPPED_OFFLINE_NO_NHANES_CACHE"}`.
- All imputation, scaling, and Platt probability calibration fit strictly inside
  Repeated Stratified 5x5 Cross-Validation training folds.
- Research screening prototype ONLY — not a clinical diagnostic test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.evaluation.honest_eval import (
    calculate_clinical_metrics,
    compute_bootstrap_confidence_intervals,
    evaluate_gate_verdict,
)

REQUIRED_NHANES_XPT = (
    "nhanes_2017_glu.xpt",
    "nhanes_2017_ins.xpt",
    "nhanes_2017_ghb.xpt",
    "nhanes_2017_bmx.xpt",
    "nhanes_2017_bpx.xpt",
    "nhanes_2017_demo.xpt",
)

NON_INVASIVE_FEATURES: List[str] = [
    "age_yrs",
    "bmi",
    "waist_cm",
    "whr",
    "sbp_mmhg",
    "dbp_mmhg",
    "pulse_bpm",
    "bmi_x_whr",
    "pulse_pressure",
]


def load_real_nhanes_reproductive_female_cohort(
    cache_dir: Path = ROOT / "data" / "online",
) -> Tuple[Optional[pd.DataFrame], Dict[str, Any]]:
    """Load real CDC NHANES 2017–2018 female reproductive-age cohort (ages 18–45) from local cache.

    Never fabricates or falls back to synthetic rows when offline.
    """
    missing_files = [f for f in REQUIRED_NHANES_XPT if not (cache_dir / f).exists()]
    if missing_files:
        return None, {
            "status": "SKIPPED_OFFLINE_NO_NHANES_CACHE",
            "missing_files": missing_files,
            "note": "Zero synthetic fallback permitted. Cache NHANES 2017–2018 XPT files in data/online/ to train.",
        }

    df_glu = pd.read_sas(cache_dir / "nhanes_2017_glu.xpt", format="xport")[["SEQN", "LBXGLU"]]
    df_ins = pd.read_sas(cache_dir / "nhanes_2017_ins.xpt", format="xport")[["SEQN", "LBXIN"]]
    df_ghb = pd.read_sas(cache_dir / "nhanes_2017_ghb.xpt", format="xport")[["SEQN", "LBXGH"]]
    df_bmx = pd.read_sas(cache_dir / "nhanes_2017_bmx.xpt", format="xport")[["SEQN", "BMXBMI", "BMXWAIST", "BMXHIP"]]
    df_bpx = pd.read_sas(cache_dir / "nhanes_2017_bpx.xpt", format="xport")[["SEQN", "BPXPLS", "BPXSY1", "BPXDI1"]]
    df_demo = pd.read_sas(cache_dir / "nhanes_2017_demo.xpt", format="xport")[["SEQN", "RIDAGEYR", "RIAGENDR"]]

    m = df_demo.merge(df_bmx, on="SEQN", how="inner")
    m = m.merge(df_bpx, on="SEQN", how="left")
    m = m.merge(df_glu, on="SEQN", how="left")
    m = m.merge(df_ins, on="SEQN", how="left")
    m = m.merge(df_ghb, on="SEQN", how="left")

    # Filter strictly to real females aged 18-45 (RIAGENDR == 2 in NHANES)
    m = m[(m["RIAGENDR"] == 2) & (m["RIDAGEYR"] >= 18) & (m["RIDAGEYR"] <= 45)].copy()
    m = m.drop_duplicates(subset=["SEQN"], keep="first")

    # Compute real clinical columns & lab-verified targets (zero synthetic proxies)
    out = pd.DataFrame({
        "seqn": m["SEQN"].astype(int),
        "age_yrs": pd.to_numeric(m["RIDAGEYR"], errors="coerce"),
        "bmi": pd.to_numeric(m["BMXBMI"], errors="coerce"),
        "waist_cm": pd.to_numeric(m["BMXWAIST"], errors="coerce"),
        "hip_cm": pd.to_numeric(m["BMXHIP"], errors="coerce"),
        "sbp_mmhg": pd.to_numeric(m["BPXSY1"], errors="coerce"),
        "dbp_mmhg": pd.to_numeric(m["BPXDI1"], errors="coerce"),
        "pulse_bpm": pd.to_numeric(m["BPXPLS"], errors="coerce"),
        "fasting_glucose_mg_dl": pd.to_numeric(m["LBXGLU"], errors="coerce"),
        "fasting_insulin_uiu_ml": pd.to_numeric(m["LBXIN"], errors="coerce"),
        "hba1c_pct": pd.to_numeric(m["LBXGH"], errors="coerce"),
    })
    out["whr"] = out["waist_cm"] / out["hip_cm"].replace(0, np.nan)
    out["bmi_x_whr"] = out["bmi"] * out["whr"]
    out["pulse_pressure"] = out["sbp_mmhg"] - out["dbp_mmhg"]
    out["homa_ir"] = (out["fasting_glucose_mg_dl"] * out["fasting_insulin_uiu_ml"]) / 405.0

    # Real lab-verified binary outcomes (NaN where lab was not drawn)
    out["target_insulin_resistance"] = np.where(
        out["homa_ir"].notna(), (out["homa_ir"] >= 2.5).astype(float), np.nan
    )
    out["target_prediabetes_hba1c"] = np.where(
        out["hba1c_pct"].notna(), (out["hba1c_pct"] >= 5.7).astype(float), np.nan
    )
    out["source_provenance"] = "CDC_NHANES_2017_2018_REAL_FEMALE_18_45"

    hashes = {
        f: hashlib.sha256((cache_dir / f).read_bytes()).hexdigest()[:16]
        for f in REQUIRED_NHANES_XPT
    }
    meta = {
        "status": "LOADED_REAL_NHANES_2017_2018",
        "cohort_filter": "Females (RIAGENDR == 2), ages 18–45",
        "total_females_18_45": int(len(out)),
        "n_with_homa_ir": int(out["target_insulin_resistance"].notna().sum()),
        "n_with_hba1c": int(out["target_prediabetes_hba1c"].notna().sum()),
        "file_sha256_prefixes": hashes,
    }
    return out.reset_index(drop=True), meta


def _build_screener_pipeline(random_state: int = 42) -> Pipeline:
    ens = VotingClassifier(
        estimators=[
            ("lr", LogisticRegression(C=0.7, max_iter=2000, class_weight="balanced", random_state=random_state)),
            ("rf", RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=10, class_weight="balanced", random_state=random_state, n_jobs=1)),
            ("gb", HistGradientBoostingClassifier(max_iter=70, max_depth=4, min_samples_leaf=15, learning_rate=0.05, random_state=random_state)),
        ],
        voting="soft",
        weights=[1.5, 1.5, 1.5],
    )
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", ens),
    ])


def train_and_evaluate_nhanes_screeners(
    cache_dir: Path = ROOT / "data" / "online",
    output_json: Optional[Path] = ROOT / "models" / "trained" / "nhanes_metabolic_screener.json",
    output_model: Optional[Path] = ROOT / "models" / "trained" / "nhanes_metabolic_screener.joblib",
    n_splits: int = 5,
    n_repeats: int = 5,
    n_bootstrap: int = 500,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Run strict 5x5 CV for NHANES Insulin Resistance & Prediabetes non-invasive screeners."""
    df, meta = load_real_nhanes_reproductive_female_cohort(cache_dir=cache_dir)
    if df is None:
        return meta

    targets = {
        "insulin_resistance_homa_ir_ge_2_5": {
            "col": "target_insulin_resistance",
            "label": "Lab-Verified Insulin Resistance (HOMA-IR >= 2.5)",
        },
        "prediabetes_hba1c_ge_5_7": {
            "col": "target_prediabetes_hba1c",
            "label": "Lab-Verified Prediabetes / Dysglycemia (HbA1c >= 5.7%)",
        },
    }

    rskf = RepeatedStratifiedKFold(n_splits=n_splits, n_repeats=n_repeats, random_state=random_state)
    eval_results: Dict[str, Any] = {}
    fitted_models: Dict[str, Any] = {}

    for key, tinfo in targets.items():
        sub = df.dropna(subset=[tinfo["col"]]).copy().reset_index(drop=True)
        X = sub[NON_INVASIVE_FEATURES].copy()
        y = sub[tinfo["col"]].astype(int).to_numpy()
        n_pos = int(np.sum(y == 1))

        ids: List[int] = []
        y_true_all: List[int] = []
        y_prob_all: List[float] = []

        for fold_idx, (tr_idx, te_idx) in enumerate(rskf.split(X, y), start=1):
            cal = CalibratedClassifierCV(
                estimator=_build_screener_pipeline(random_state=random_state + fold_idx),
                method="sigmoid",
                cv=3,
            )
            cal.fit(X.iloc[tr_idx], y[tr_idx])
            p_te = cal.predict_proba(X.iloc[te_idx])[:, 1]
            ids.extend(te_idx.tolist())
            y_true_all.extend(y[te_idx].tolist())
            y_prob_all.extend(p_te.tolist())

        unique_oof = (
            pd.DataFrame({"id": ids, "y": y_true_all, "p": y_prob_all})
            .groupby("id")
            .agg({"y": "first", "p": "mean"})
        )
        summary = compute_bootstrap_confidence_intervals(
            unique_oof["y"].to_numpy(), unique_oof["p"].to_numpy(), n_bootstrap=n_bootstrap, random_state=random_state
        )
        verdict, gate_checks = evaluate_gate_verdict(summary)

        # Fit production calibrated screener on full real NHANES cohort
        prod_cal = CalibratedClassifierCV(
            estimator=_build_screener_pipeline(random_state=random_state),
            method="sigmoid",
            cv=5,
        )
        prod_cal.fit(X, y)
        fitted_models[key] = {
            "model": prod_cal,
            "features": list(NON_INVASIVE_FEATURES),
            "cohort_prevalence": round(n_pos / len(y), 4),
            "label": tinfo["label"],
        }

        eval_results[key] = {
            "label": tinfo["label"],
            "n_patients": int(len(y)),
            "n_positive": n_pos,
            "prevalence": round(n_pos / len(y), 4),
            "features": list(NON_INVASIVE_FEATURES),
            "metrics": summary,
            "gate_evaluation": gate_checks,
            "verdict": verdict,
        }

    report = {
        "protocol": {
            "name": "CDC NHANES 2017–2018 Reproductive-Age Female Metabolic Complication Screener (5x5 CV)",
            "zero_synthetic_rows": True,
            "zero_lab_leakage_in_features": True,
            "n_splits": n_splits,
            "n_repeats": n_repeats,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            **meta,
        },
        "models": eval_results,
        "disclaimer": "Non-invasive screening estimate trained on CDC NHANES general female cohort (ages 18–45); confirmatory fasting labs / HbA1c required for diagnosis.",
    }

    if output_json is not None:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if output_model is not None:
        output_model.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"models": fitted_models, "report": report}, output_model)

    return report


def main():
    parser = argparse.ArgumentParser(description="Train & evaluate real CDC NHANES metabolic complication screeners (5x5 CV).")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "data" / "online")
    parser.add_argument("--output-json", type=Path, default=ROOT / "models" / "trained" / "nhanes_metabolic_screener.json")
    parser.add_argument("--output-model", type=Path, default=ROOT / "models" / "trained" / "nhanes_metabolic_screener.joblib")
    args = parser.parse_args()

    res = train_and_evaluate_nhanes_screeners(
        cache_dir=args.cache_dir,
        output_json=args.output_json,
        output_model=args.output_model,
    )
    if res.get("status") == "SKIPPED_OFFLINE_NO_NHANES_CACHE":
        print(f"Skipped gracefully offline: {res['note']}")
        return
    print("\n=== CDC NHANES 2017–2018 REAL METABOLIC COMPLICATION SCREENERS (5x5 CV, ZERO SYNTHETIC) ===")
    for k, m in res["models"].items():
        mt = m["metrics"]
        print(
            f"  • {m['label']:<52} N={m['n_patients']:4d} (prev={m['prevalence']*100:4.1f}%) | "
            f"AUC={mt['roc_auc']['mean']:.4f} ({mt['roc_auc']['ci_lower']:.4f}-{mt['roc_auc']['ci_upper']:.4f}) | "
            f"Brier={mt['brier_score']['mean']:.4f} | ECE={mt['expected_calibration_error']['mean']:.4f} | "
            f"Verdict={m['verdict']}"
        )


if __name__ == "__main__":
    main()
