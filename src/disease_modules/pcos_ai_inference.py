"""PCOS / PCOD Tier-Routed Calibrated & Split-Conformal AI Inference Engine (V12.0).

Research / risk-screening prototype ONLY — NOT a clinical diagnostic device.

Key V12.0 Scientific Honesty Upgrades:
1. Fixed `Cycle(R/I)` encoding aligned with `data/public/PCOS_data.csv`:
   - `4` (or `5`) = Irregular (`cycle_irregular=True`)
   - `2` = Regular (`cycle_irregular=False`)
   (Converted inside fold-isolated `ClinicalPCOSPreprocessor` to clean binary `cycle_irregular_bin`.)
2. Separated `bleeding_duration_days` (`"Cycle length(days)"` in `PCOS_data.csv`, median 5d, max 12d)
   from `cycle_interval_days` (inter-menstrual interval 28–58d) so passing `cycle_length=48` NEVER
   injects an out-of-distribution spike into the scaler.
3. Automatic Tier Routing across 3 separate calibrated + Split-Conformal LAC models:
   - Tier A: Non-invasive screening (Symptoms + BMI/WHR + Pulse/BP — zero labs, zero ultrasound)
   - Tier B: Tier A + Cleaned Blood Hormone Panel (AMH, LH, FSH, TSH, PRL, RBS, Vit D3)
   - Tier C: Tier B + Pelvic Ultrasound Morphology (Follicle counts L/R, Endometrium)
4. Outputs BOTH:
   - `calibrated_probability_clinic` (at cohort prevalence ~32.7%)
   - `calibrated_probability_population` (Bayes prior-odds adjusted to ~10% general population)
   - `prediction_set` (`[0]`, `[1]`, or `[0, 1]`) and honest conformal verdict:
     `CONFIDENT_LOW_RISK`, `CONFIDENT_HIGH_RISK`, or `UNCERTAIN_ABSTAIN_NEEDS_TEST`.
5. Honest guideline-anchored complication checks (zero fabricated percentages on missing labs).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd

from src.evaluation.clinical_preprocessor import (
    TIER_A_FEATURES,
    TIER_B_LABS,
    TIER_C_ULTRASOUND,
    TIER_SPECS,
    bayes_prior_odds_adjust,
)

MODEL_PATH = ROOT / "models" / "trained" / "pcos_ensemble_v9.joblib"
MANIFEST_PATH = ROOT / "models" / "trained" / "model_manifest.json"

# Clean Clinical Feature Aliases (medically irrelevant confounders & phantom wearable cols removed).
# CRITICAL: "Cycle length(days)" in PCOS_data.csv is menstrual BLEEDING DURATION (median 5d, max 12d),
# NOT inter-menstrual cycle interval (28-58d). Keep them strictly separated!
FEATURE_ALIASES: Dict[str, List[str]] = {
    "Age (yrs)": ["age", "age_years", "age_yrs", "patient_age"],
    "BMI": ["bmi", "body_mass_index"],
    "Pulse rate(bpm)": ["pulse", "pulse_rate", "pulse_rate_bpm", "heart_rate", "hr", "hr_bpm", "resting_hr_bpm"],
    "BP _Systolic (mmHg)": ["sbp", "systolic_bp", "systolic", "bp_sys", "bp_systolic"],
    "BP _Diastolic (mmHg)": ["dbp", "diastolic_bp", "diastolic", "bp_dia", "bp_diastolic"],
    "Waist:Hip Ratio": ["whr", "waist_hip_ratio", "waist_to_hip", "waist_to_hip_ratio"],
    "Cycle(R/I)": ["cycle_irregular", "cycle_type", "cycle_regularity", "cycle", "menstrual_irregularity"],
    "Cycle length(days)": [
        "bleeding_duration_days",
        "bleeding_days",
        "menses_duration_days",
        "period_duration_days",
    ],
    "hair growth(Y/N)": ["hair_growth", "hirsutism", "hirsutism_present", "has_hirsutism", "excess_hair", "facial_hair"],
    "Pimples(Y/N)": ["pimples", "acne", "acne_present", "has_acne", "severe_acne"],
    "Hair loss(Y/N)": ["hair_loss", "alopecia", "thinning_hair", "scalp_hair_loss"],
    "Skin darkening (Y/N)": ["skin_darkening", "acanthosis_nigricans", "dark_patches", "neck_darkening"],
    "Weight gain(Y/N)": ["weight_gain", "unexplained_weight_gain", "weight_increase"],
    "Reg.Exercise(Y/N)": ["exercise", "regular_exercise", "active_lifestyle", "physical_activity"],
    "Fast food (Y/N)": ["fast_food", "junk_food", "processed_food"],
    "AMH(ng/mL)": ["amh", "amh_level", "amh_ng_ml", "anti_mullerian_hormone"],
    "LH(mIU/mL)": ["lh", "lh_level", "lh_miu_ml", "lh_mIU_ml"],
    "FSH(mIU/mL)": ["fsh", "fsh_level", "fsh_miu_ml", "fsh_mIU_ml"],
    "TSH (mIU/L)": ["tsh", "tsh_level", "tsh_uiu_ml", "thyroid_stimulating_hormone"],
    "PRL(ng/mL)": ["prl", "prolactin", "prolactin_ng_ml"],
    "RBS(mg/dl)": ["rbs", "glucose", "fasting_glucose", "fasting_glucose_mg_dl", "blood_glucose", "blood_sugar", "glucose_mg_dl"],
    "Vit D3 (ng/mL)": ["vit_d", "vit_d3", "vitamin_d", "vitamin_d3", "vit_d3_ng_ml"],
    "Follicle No. (L)": ["follicles_l", "follicles_left", "follicle_count_left"],
    "Follicle No. (R)": ["follicles_r", "follicles_right", "follicle_count_right"],
    "Endometrium (mm)": ["endometrium", "endometrial_thickness", "endometrium_mm"],
}

CYCLE_INTERVAL_ALIASES = (
    "cycle_interval_days",
    "usual_cycle_length_days",
    "cycle_length",
    "cycle_length_days",
    "intermenstrual_interval_days",
)

# Standard Benchmark Test Cases
BENCHMARK_SUBJECTS: Dict[str, Dict[str, Any]] = {
    "PCOS_Phenotype_A_Severe": {
        "description": "24-year-old with classic severe PCOS: irregular cycle (48d interval), hirsutism, acne, high AMH (7.8 ng/mL), 15 follicles per ovary, elevated glucose (116 mg/dL), and BMI 28.4 kg/m².",
        "data": {
            "age": 24,
            "weight": 72.0,
            "height": 159.0,
            "bmi": 28.4,
            "cycle_irregular": True,
            "cycle_interval_days": 48,
            "bleeding_duration_days": 5,
            "hirsutism": True,
            "acne": True,
            "skin_darkening": True,
            "weight_gain": True,
            "follicles_l": 15,
            "follicles_r": 16,
            "amh": 7.8,
            "lh": 14.2,
            "fsh": 4.8,
            "glucose": 116.0,
            "sbp": 128.0,
            "dbp": 84.0,
            "pulse": 82,
        },
        "expected": {"has_pcod": True, "phenotype": "Phenotype A (Classic / Full)", "glycemic_risk": True},
    },
    "Healthy_Control_Normal": {
        "description": "25-year-old healthy subject with regular 28-day cycle interval, normal BMI (20.5), no hirsutism, 5 follicles per ovary, normal fasting glucose (84 mg/dL), and normal vitals.",
        "data": {
            "age": 25,
            "weight": 54.0,
            "height": 162.0,
            "bmi": 20.5,
            "cycle_irregular": False,
            "cycle_interval_days": 28,
            "bleeding_duration_days": 5,
            "hirsutism": False,
            "acne": False,
            "skin_darkening": False,
            "weight_gain": False,
            "follicles_l": 5,
            "follicles_r": 4,
            "amh": 2.2,
            "lh": 5.1,
            "fsh": 5.4,
            "glucose": 84.0,
            "sbp": 110.0,
            "dbp": 72.0,
            "pulse": 68,
        },
        "expected": {"has_pcod": False, "phenotype": "No PCOS (Normal Physiology)", "glycemic_risk": False},
    },
    "Lean_PCOS_Phenotype_C": {
        "description": "22-year-old lean subject (BMI 20.2) with ovulatory PCOS: regular cycle (29d interval) but severe hirsutism, acne, elevated AMH (6.5 ng/mL), and polycystic ovaries (14 follicles).",
        "data": {
            "age": 22,
            "weight": 51.0,
            "height": 159.0,
            "bmi": 20.2,
            "cycle_irregular": False,
            "cycle_interval_days": 29,
            "bleeding_duration_days": 5,
            "hirsutism": True,
            "acne": True,
            "skin_darkening": False,
            "weight_gain": False,
            "follicles_l": 14,
            "follicles_r": 13,
            "amh": 6.5,
            "lh": 11.0,
            "fsh": 5.2,
            "glucose": 90.0,
            "sbp": 114.0,
            "dbp": 74.0,
            "pulse": 72,
        },
        "expected": {"has_pcod": True, "phenotype": "Phenotype C (Ovulatory PCOS)", "glycemic_risk": False},
    },
    "Metabolic_PCOS_Insulin_Resistant": {
        "description": "27-year-old with metabolic PCOS: amenorrhea (58d interval), acanthosis nigricans, BMI 31.2 kg/m², elevated fasting blood sugar (128 mg/dL), and resting heart rate 86 bpm.",
        "data": {
            "age": 27,
            "weight": 83.0,
            "height": 163.0,
            "bmi": 31.2,
            "cycle_irregular": True,
            "cycle_interval_days": 58,
            "bleeding_duration_days": 4,
            "hirsutism": True,
            "acne": False,
            "skin_darkening": True,
            "weight_gain": True,
            "follicles_l": 12,
            "follicles_r": 14,
            "amh": 5.9,
            "glucose": 128.0,
            "sbp": 132.0,
            "dbp": 86.0,
            "pulse": 86,
        },
        "expected": {"has_pcod": True, "phenotype": "Phenotype A (Classic / Full)", "glycemic_risk": True},
    },
}


def _parse_cycle_ri_value(val: Any, is_raw_csv_col: bool = False) -> float:
    """Encode Cycle(R/I) consistently with PCOS_data.csv: 4.0 = Irregular, 2.0 = Regular.

    In `data/public/PCOS_data.csv`:
      - `2` = Regular (308 healthy / 82 PCOS)
      - `4` = Irregular (56 healthy / 94 PCOS)
      - `5` = Irregular typo (0 healthy / 1 PCOS)
    """
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    if isinstance(val, bool):
        return 4.0 if val else 2.0

    s = str(val).strip().lower()
    if s in ("", "none", "nan", "null", "na"):
        return np.nan
    if s in ("i", "irregular", "irreg", "true", "yes", "y"):
        return 4.0
    if s in ("r", "regular", "reg", "false", "no", "n"):
        return 2.0

    try:
        num = float(s)
    except ValueError:
        return np.nan

    if is_raw_csv_col:
        # Raw PCOS_data.csv convention: >= 4 is Irregular, 2 is Regular; binary 1 -> Irregular, 0 -> Regular
        if num >= 4.0 or num == 1.0:
            return 4.0
        if num in (0.0, 2.0):
            return 2.0
        return np.nan

    # Alias like cycle_irregular / cycle_regularity:
    # 1 or >=4 means Irregular; 0 or 2 means Regular
    if num >= 4.0 or num == 1.0:
        return 4.0
    if num in (0.0, 2.0):
        return 2.0
    return np.nan


def _parse_binary_yn(val: Any) -> float:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return np.nan
    if isinstance(val, bool):
        return 1.0 if val else 0.0
    s = str(val).strip().lower()
    if s in ("", "none", "nan", "null", "na"):
        return np.nan
    if s in ("yes", "y", "true", "1", "1.0"):
        return 1.0
    if s in ("no", "n", "false", "0", "0.0"):
        return 0.0
    try:
        return 1.0 if float(s) >= 0.5 else 0.0
    except ValueError:
        return np.nan


def extract_cycle_interval_days(raw_input: Dict[str, Any]) -> Optional[float]:
    """Extract inter-menstrual cycle interval (typically 21–90+ days), distinct from bleeding duration."""
    flat = {str(k).strip().lower(): v for k, v in raw_input.items()}
    for key in CYCLE_INTERVAL_ALIASES:
        if key in flat and flat[key] is not None:
            try:
                val = float(flat[key])
                if not np.isnan(val) and val > 0:
                    # Only treat values >= 15 as inter-menstrual interval (unless explicitly named cycle_interval_days)
                    if key in ("cycle_interval_days", "intermenstrual_interval_days") or val >= 15.0:
                        return val
            except (TypeError, ValueError):
                pass

    # If user erroneously put inter-menstrual interval (>14d) into raw "Cycle length(days)"
    raw_cl = raw_input.get("Cycle length(days)")
    if raw_cl is not None:
        try:
            val = float(raw_cl)
            if not np.isnan(val) and val > 14.0:
                return val
        except (TypeError, ValueError):
            pass
    return None


def extract_bleeding_duration_days(raw_input: Dict[str, Any]) -> Optional[float]:
    """Extract menstrual bleeding duration in days (median 5d, max 12d in PCOS_data.csv)."""
    flat = {str(k).strip().lower(): v for k, v in raw_input.items()}
    for key in ("bleeding_duration_days", "bleeding_days", "menses_duration_days", "period_duration_days"):
        if key in flat and flat[key] is not None:
            try:
                val = float(flat[key])
                if not np.isnan(val) and 0.0 <= val <= 14.0:
                    return val
            except (TypeError, ValueError):
                pass

    # Accept raw CSV "Cycle length(days)" ONLY when within realistic bleeding duration (<= 14 days)
    raw_cl = raw_input.get("Cycle length(days)")
    if raw_cl is not None:
        try:
            val = float(raw_cl)
            if not np.isnan(val) and 0.0 <= val <= 14.0:
                return val
        except (TypeError, ValueError):
            pass
    return None


class PCOSAIPredictor:
    """Tier-Routed Calibrated + Split-Conformal LAC Predictor for PCOS Risk Screening."""

    def __init__(self, model_file: Optional[Path] = None):
        self.model_path = Path(model_file) if model_file else MODEL_PATH
        self._bundle: Optional[Dict[str, Any]] = None
        self.tier_models: Dict[str, Dict[str, Any]] = {}
        self.cohort_prevalence: float = 177.0 / 541.0
        self.population_prevalence: float = 0.10
        self._load_model()

    def _load_model(self):
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained model not found at {self.model_path}. Run '.venv/bin/python src/train_models.py' first."
            )
        self._bundle = joblib.load(self.model_path)
        self.detection_pipeline = self._bundle["detection_pipeline"]
        self.complication_pipelines = self._bundle.get("complication_pipelines", {})
        self.feature_cols = list(self._bundle["feature_cols"])
        self.metrics = self._bundle.get("metrics", {})
        self.cohort_prevalence = float(self._bundle.get("cohort_prevalence", 177.0 / 541.0))
        self.population_prevalence = float(self._bundle.get("population_prevalence", 0.10))

        # Load Tier A / B / C conformal models from bundle or sibling standalone files
        self.tier_models = dict(self._bundle.get("tier_models", {}))
        if not self.tier_models:
            parent = self.model_path.parent
            for tk in ("tier_a", "tier_b", "tier_c"):
                tp = parent / f"pcos_{tk}.joblib"
                if tp.exists():
                    self.tier_models[tk] = joblib.load(tp)

    def normalize_input(
        self,
        raw_input: Dict[str, Any],
        target_features: Optional[Sequence[str]] = None,
    ) -> pd.DataFrame:
        """Map user-supplied input dictionary to clean canonical raw clinical features.

        - Maps `cycle_irregular=True` -> `4.0`, `False` -> `2.0` (matching PCOS_data.csv).
        - Strictly separates `bleeding_duration_days` (`Cycle length(days)`) from `cycle_interval_days`
          so passing `cycle_length=48` NEVER injects an out-of-distribution spike.
        - Never fabricates defaults for unprovided labs or ultrasound values (leaves them `NaN`).
        """
        cols = list(target_features) if target_features is not None else list(self.feature_cols)
        flat_input: Dict[str, Any] = {str(k).strip().lower(): v for k, v in raw_input.items()}
        mapped: Dict[str, Any] = {}

        # 1. Bilateral follicle splitting ONLY when follicle_count / follicles is actually provided
        for fk in ("follicles", "follicle_count", "ultrasound_follicle_count"):
            if fk in flat_input and flat_input[fk] is not None:
                try:
                    val = float(flat_input[fk])
                    if not np.isnan(val):
                        if "follicles_l" not in flat_input and "Follicle No. (L)" not in raw_input:
                            mapped["Follicle No. (L)"] = val
                        if "follicles_r" not in flat_input and "Follicle No. (R)" not in raw_input:
                            mapped["Follicle No. (R)"] = val
                        break
                except (TypeError, ValueError):
                    pass

        # 2. Derive BMI ONLY when real height & weight are provided and BMI is absent
        if "bmi" not in flat_input and "BMI" not in raw_input:
            w = flat_input.get("weight", flat_input.get("weight_kg"))
            h = flat_input.get("height", flat_input.get("height_cm"))
            if w is not None and h is not None:
                try:
                    w_f, h_f = float(w), float(h)
                    h_m = h_f / 100.0 if h_f > 3.0 else h_f
                    if w_f > 0 and h_m > 0.5:
                        mapped["BMI"] = w_f / (h_m * h_m)
                except (TypeError, ValueError):
                    pass

        # 3. Derive Waist:Hip Ratio ONLY when real waist & hip are provided and WHR is absent
        if not any(k in flat_input for k in ("whr", "waist_hip_ratio", "waist_to_hip", "waist_to_hip_ratio")) and "Waist:Hip Ratio" not in raw_input:
            w_in = flat_input.get("waist", flat_input.get("waist_inch", flat_input.get("waist_cm")))
            h_in = flat_input.get("hip", flat_input.get("hip_inch", flat_input.get("hip_cm")))
            if w_in is not None and h_in is not None:
                try:
                    wf, hf = float(w_in), float(h_in)
                    if wf > 0 and hf > 0:
                        mapped["Waist:Hip Ratio"] = wf / hf
                except (TypeError, ValueError):
                    pass

        # 4. Separate bleeding duration vs inter-menstrual cycle interval
        bleed_days = extract_bleeding_duration_days(raw_input)
        interval_days = extract_cycle_interval_days(raw_input)

        # 5. Map each target column cleanly
        for target_col in cols:
            if target_col in mapped:
                continue

            # Special handling for bleeding duration column "Cycle length(days)"
            if target_col == "Cycle length(days)":
                mapped[target_col] = bleed_days if bleed_days is not None else np.nan
                continue

            # Special handling for Cycle(R/I)
            if target_col == "Cycle(R/I)":
                val_found = np.nan
                if "Cycle(R/I)" in raw_input:
                    val_found = _parse_cycle_ri_value(raw_input["Cycle(R/I)"], is_raw_csv_col=True)
                elif "cycle(r/i)" in flat_input:
                    val_found = _parse_cycle_ri_value(flat_input["cycle(r/i)"], is_raw_csv_col=True)
                else:
                    for alias in FEATURE_ALIASES["Cycle(R/I)"]:
                        if alias in flat_input and flat_input[alias] is not None:
                            val_found = _parse_cycle_ri_value(flat_input[alias], is_raw_csv_col=False)
                            if not np.isnan(val_found):
                                break
                # If Cycle(R/I) wasn't explicitly supplied, infer from real cycle_interval_days
                if np.isnan(val_found) and interval_days is not None:
                    if interval_days > 35.0 or (15.0 <= interval_days < 21.0):
                        val_found = 4.0
                    elif 21.0 <= interval_days <= 35.0:
                        val_found = 2.0
                mapped[target_col] = val_found
                continue

            # Direct match
            raw_val = None
            has_val = False
            if target_col in raw_input:
                raw_val = raw_input[target_col]
                has_val = True
            elif target_col.lower() in flat_input:
                raw_val = flat_input[target_col.lower()]
                has_val = True
            else:
                for alias in FEATURE_ALIASES.get(target_col, []):
                    a_low = alias.lower()
                    if a_low in flat_input:
                        raw_val = flat_input[a_low]
                        has_val = True
                        break

            if not has_val or raw_val is None:
                mapped[target_col] = np.nan
            elif target_col.endswith("(Y/N)"):
                mapped[target_col] = _parse_binary_yn(raw_val)
            else:
                try:
                    mapped[target_col] = float(raw_val)
                except (TypeError, ValueError):
                    mapped[target_col] = np.nan

        return pd.DataFrame([mapped], columns=cols)

    def select_tier(self, raw_input: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        """Route patient automatically to the highest tier whose required inputs are actually present.

        Never routes to a tier that would fabricate missing ultrasound or missing blood labs:
        - Tier C requires: blood hormone lab(s) present AND bilateral/unilateral follicle count present.
        - Tier B requires: blood hormone lab(s) present (zero ultrasound required).
        - Tier A requires: non-invasive screening features only (zero labs, zero ultrasound).
        """
        full_df = self.normalize_input(raw_input, target_features=TIER_SPECS["tier_c"]["features"])
        row = full_df.iloc[0]

        present_a = [c for c in TIER_A_FEATURES if pd.notna(row[c])]
        present_b = [c for c in TIER_B_LABS if pd.notna(row[c])]
        present_c = [c for c in TIER_C_ULTRASOUND if pd.notna(row[c])]

        has_ultrasound_follicles = any(
            pd.notna(row[c]) for c in ("Follicle No. (L)", "Follicle No. (R)")
        )
        has_blood_labs = len(present_b) >= 1

        if has_ultrasound_follicles and has_blood_labs and "tier_c" in self.tier_models:
            selected_tier = "tier_c"
        elif has_blood_labs and "tier_b" in self.tier_models:
            selected_tier = "tier_b"
        elif "tier_a" in self.tier_models:
            selected_tier = "tier_a"
        else:
            selected_tier = "tier_c"

        tier_feats = TIER_SPECS[selected_tier]["features"]
        present_in_tier = [c for c in tier_feats if pd.notna(row[c])]
        missing_in_tier = [c for c in tier_feats if pd.isna(row[c])]
        missing_ratio = len(missing_in_tier) / max(1, len(tier_feats))

        # Flag insufficient data when user provided almost nothing
        total_present = len(present_a) + len(present_b) + len(present_c)
        insufficient_data = (total_present < 3) or (len(present_a) < 2 and not has_blood_labs and not has_ultrasound_follicles)

        routing_info = {
            "selected_tier": selected_tier,
            "tier_name": TIER_SPECS[selected_tier]["tier_name"],
            "tier_a_present_count": len(present_a),
            "tier_b_labs_present_count": len(present_b),
            "tier_c_ultrasound_present_count": len(present_c),
            "present_features": present_in_tier,
            "missing_features": missing_in_tier,
            "missing_ratio": round(missing_ratio, 4),
            "insufficient_data": insufficient_data,
            "labs_available": has_blood_labs,
            "ultrasound_available": has_ultrasound_follicles,
        }
        return selected_tier, routing_info

    def _evaluate_honest_guideline_complications(self, subject: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate PCOS complication risk strictly from real entered values (zero fake percentages)."""
        flat = {str(k).strip().lower(): v for k, v in subject.items()}

        def _num(*keys: str) -> Optional[float]:
            for k in keys:
                if k in flat and flat[k] is not None:
                    try:
                        v = float(flat[k])
                        if not np.isnan(v):
                            return v
                    except (TypeError, ValueError):
                        pass
            return None

        glucose = _num("fasting_glucose", "fasting_glucose_mg_dl", "glucose", "glucose_mg_dl", "rbs", "rbs(mg/dl)")
        insulin = _num("fasting_insulin", "fasting_insulin_uiu_ml", "insulin", "insulin_uiu_ml")
        hba1c = _num("hba1c", "hba1c_pct")
        sbp = _num("sbp", "systolic_bp", "bp _systolic (mmhg)", "bp_sys")
        dbp = _num("dbp", "diastolic_bp", "bp _diastolic (mmhg)", "bp_dia")
        bmi = _num("bmi", "body_mass_index")
        whr = _num("whr", "waist_hip_ratio", "waist_to_hip_ratio", "waist:hip ratio")
        days_since = _num("days_since_last_period")
        interval_days = extract_cycle_interval_days(subject)
        cycle_irr_raw = flat.get("cycle_irregular")
        cycle_irr = bool(cycle_irr_raw) if cycle_irr_raw is not None else None

        domains: Dict[str, Any] = {}
        flagged: List[str] = []

        # 1. Glycemic / Insulin Resistance (ADA 2024)
        homa_ir = round((glucose * insulin) / 405.0, 2) if (glucose is not None and insulin is not None) else None
        if glucose is None and hba1c is None:
            domains["glycemic_complication"] = {
                "name": "Glycemic & Insulin Resistance Risk (ADA 2024)",
                "status": "CLINICAL_DATA_NEEDED",
                "detected": False,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": "CLINICAL_DATA_NEEDED",
                "description": "Missing fasting glucose and HbA1c. Order Fasting Plasma Glucose, HbA1c, and Fasting Insulin (or 75g OGTT).",
                "tests_needed": ["Fasting Plasma Glucose", "HbA1c", "Fasting Insulin (for true HOMA-IR)"],
            }
        else:
            is_high = bool(
                (glucose is not None and glucose >= 126.0)
                or (hba1c is not None and hba1c >= 6.5)
                or (homa_ir is not None and homa_ir >= 3.8)
            )
            is_mod = bool(
                (glucose is not None and glucose >= 100.0)
                or (hba1c is not None and hba1c >= 5.7)
                or (homa_ir is not None and homa_ir >= 2.5)
            )
            tier = "HIGH" if is_high else ("MODERATE" if is_mod else "LOW")
            det_flag = is_high or is_mod
            if det_flag:
                flagged.append("Glycemic & Insulin Resistance Risk (ADA 2024)")
            notes = []
            if glucose is not None:
                notes.append(f"Glucose={glucose:.1f} mg/dL")
            if hba1c is not None:
                notes.append(f"HbA1c={hba1c:.1f}%")
            if homa_ir is not None:
                notes.append(f"HOMA-IR={homa_ir:.2f}")
            domains["glycemic_complication"] = {
                "name": "Glycemic & Insulin Resistance Risk (ADA 2024)",
                "status": "EVALUATED_GUIDELINE",
                "detected": det_flag,
                "probability_pct": None,  # Deterministic guideline tier, not a fabricated ML %
                "risk_score_pct": None,
                "severity_tier": tier,
                "description": f"ADA 2024 assessment from entered labs ({', '.join(notes)}).",
                "homa_ir": homa_ir,
            }

        # 2. Cardiovascular / Hypertension (ACC/AHA)
        if sbp is None and dbp is None:
            domains["cardiovascular_complication"] = {
                "name": "Cardiovascular & Hypertension Risk (ACC/AHA)",
                "status": "CLINICAL_DATA_NEEDED",
                "detected": False,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": "CLINICAL_DATA_NEEDED",
                "description": "No blood pressure entered. Measure standardized seated BP and fasting lipid profile.",
                "tests_needed": ["Standardized Seated Blood Pressure", "Fasting Lipid Panel"],
            }
        else:
            s_v = sbp if sbp is not None else 0.0
            d_v = dbp if dbp is not None else 0.0
            if s_v >= 140.0 or d_v >= 90.0:
                c_tier, det_flag = "HIGH", True
            elif s_v >= 130.0 or d_v >= 80.0:
                c_tier, det_flag = "MODERATE", True
            elif s_v >= 120.0:
                c_tier, det_flag = "ELEVATED", False
            else:
                c_tier, det_flag = "LOW", False
            if det_flag:
                flagged.append("Cardiovascular & Hypertension Risk (ACC/AHA)")
            domains["cardiovascular_complication"] = {
                "name": "Cardiovascular & Hypertension Risk (ACC/AHA)",
                "status": "EVALUATED_GUIDELINE",
                "detected": det_flag,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": c_tier,
                "description": f"ACC/AHA BP classification from entered BP ({sbp or '—'}/{dbp or '—'} mmHg).",
            }

        # 3. Metabolic & Central Adiposity (South Asian / WHO cutoffs)
        if bmi is None and whr is None:
            domains["metabolic_complication"] = {
                "name": "Metabolic Adiposity Risk (South Asian / WHO Cutoffs)",
                "status": "CLINICAL_DATA_NEEDED",
                "detected": False,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": "CLINICAL_DATA_NEEDED",
                "description": "BMI and Waist-to-Hip Ratio not entered.",
                "tests_needed": ["Height & Weight (BMI)", "Waist & Hip Circumference"],
            }
        else:
            is_high = bool((bmi is not None and bmi >= 27.5) or (whr is not None and whr >= 0.85))
            is_mod = bool((bmi is not None and bmi >= 23.0) or (whr is not None and whr >= 0.80))
            m_tier = "HIGH" if is_high else ("MODERATE" if is_mod else "LOW")
            det_flag = is_high or is_mod
            if det_flag:
                flagged.append("Metabolic Adiposity Risk (South Asian / WHO Cutoffs)")
            domains["metabolic_complication"] = {
                "name": "Metabolic Adiposity Risk (South Asian / WHO Cutoffs)",
                "status": "EVALUATED_GUIDELINE",
                "detected": det_flag,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": m_tier,
                "description": f"Anthropometric assessment (BMI={bmi if bmi is not None else '—'}, WHR={whr if whr is not None else '—'}).",
            }

        # 4. Endometrial Hyperplasia Safety Alert (ACOG / 2023 PCOS Guideline)
        if days_since is None and interval_days is None and cycle_irr is None:
            domains["cycle_complication"] = {
                "name": "Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                "status": "CLINICAL_DATA_NEEDED",
                "detected": False,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": "CLINICAL_DATA_NEEDED",
                "description": "Menstrual interval and days since last period not entered.",
                "tests_needed": ["Days since last period", "Typical inter-menstrual interval (days)"],
            }
        else:
            if days_since is not None and days_since >= 90.0:
                e_tier, det_flag = "HIGH", True
                e_desc = f"SAFETY ALERT: {days_since:.0f} days since last period (>=90d). Prompt gynecologist evaluation recommended for endometrial protection."
            elif (days_since is not None and days_since >= 45.0) or (interval_days is not None and interval_days > 35.0) or (cycle_irr is True):
                e_tier, det_flag = "MODERATE", True
                e_desc = "Oligomenorrhea / irregular cycle pattern detected; track cycle intervals and discuss endometrial surveillance with clinician."
            else:
                e_tier, det_flag = "LOW", False
                e_desc = "Entered cycle history within normal 21–35 day frequency."
            if det_flag:
                flagged.append("Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)")
            domains["cycle_complication"] = {
                "name": "Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                "status": "EVALUATED_GUIDELINE",
                "detected": det_flag,
                "probability_pct": None,
                "risk_score_pct": None,
                "severity_tier": e_tier,
                "description": e_desc,
            }

        return {
            "domains": domains,
            "detected_complications_count": len(flagged),
            "detected_complications_list": flagged,
            "overall_complication_burden": (
                "HIGH BURDEN (3+ guideline alerts)"
                if len(flagged) >= 3
                else ("MODERATE BURDEN (1–2 guideline alerts)" if len(flagged) > 0 else "LOW / NO GUIDELINE ALERTS ON ENTERED DATA")
            ),
        }

    def predict(
        self,
        subject: Dict[str, Any],
        ground_truth: Optional[Dict[str, Any]] = None,
        population_prevalence: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Perform Tier-Routed Calibrated + Split-Conformal PCOS screening inference."""
        start_t = time.perf_counter()
        pop_prev = float(population_prevalence) if population_prevalence is not None else self.population_prevalence

        selected_tier, routing_info = self.select_tier(subject)
        tier_bundle = self.tier_models.get(selected_tier)

        if tier_bundle is not None:
            tier_feats = list(tier_bundle["features"])
            tier_df = self.normalize_input(subject, target_features=tier_feats)
            conf_clf = tier_bundle["conformal_classifier"]
            conf_res = conf_clf.predict_conformal(
                tier_df,
                missing_feature_ratio=0.0,  # Missingness handled explicitly via tier routing & insufficient_data gate
            )[0]
            p_clinic = float(conf_res.calibrated_probability)
            pred_set = list(conf_res.prediction_set)
            q_hat = float(conf_res.conformal_q_hat) if conf_res.conformal_q_hat is not None else float(tier_bundle.get("q_hat", 0.15))
            conf_level = float(conf_res.confidence_level or tier_bundle.get("confidence_level", 0.90))
        else:
            # Fallback to legacy single pipeline if tier_models missing in older joblib artifact
            tier_df = self.normalize_input(subject)
            p_clinic = float(self.detection_pipeline.predict_proba(tier_df)[0, 1])
            q_hat = 0.15
            conf_level = 0.90
            pred_set = [c for c, pc in ((0, 1.0 - p_clinic), (1, p_clinic)) if pc >= (1.0 - q_hat)]

        p_pop = float(bayes_prior_odds_adjust(p_clinic, self.cohort_prevalence, pop_prev))

        if routing_info["insufficient_data"]:
            pred_set = [0, 1]
            conformal_verdict = "UNCERTAIN_ABSTAIN_NEEDS_TEST"
            abstain_triggered = True
            abstain_reason = (
                "CLINICAL_DATA_NEEDED: Insufficient symptoms/vitals entered for reliable screening. "
                "Please record menstrual regularity, BMI/WHR, and hyperandrogenic symptoms first."
            )
        elif pred_set == [1]:
            conformal_verdict = "CONFIDENT_HIGH_RISK"
            abstain_triggered = False
            abstain_reason = f"Singleton high-risk conformal set {{1}} at {conf_level:.0%} nominal marginal coverage."
        elif pred_set == [0]:
            conformal_verdict = "CONFIDENT_LOW_RISK"
            abstain_triggered = False
            abstain_reason = f"Singleton low-risk conformal set {{0}} at {conf_level:.0%} nominal marginal coverage."
        else:
            conformal_verdict = "UNCERTAIN_ABSTAIN_NEEDS_TEST"
            abstain_triggered = True
            next_test_hint = (
                "Consider targeted blood hormone tests (AMH / LH+FSH) or pelvic ultrasound with a clinician."
                if selected_tier == "tier_a"
                else ("Consider pelvic ultrasound morphology evaluation with a clinician." if selected_tier == "tier_b" else "Borderline case — defer to specialist endocrinologist/gynecologist review.")
            )
            abstain_reason = (
                f"Ambiguous conformal set {pred_set} at {conf_level:.0%} coverage "
                f"(clinic p={p_clinic:.3f}, population p={p_pop:.3f}). {next_test_hint}"
            )

        has_pcod = bool(p_clinic >= 0.50)
        confidence_pct = p_clinic * 100.0 if has_pcod else (1.0 - p_clinic) * 100.0

        if abstain_triggered:
            risk_tier = "UNCERTAIN / ABSTAIN"
        elif p_clinic >= 0.80:
            risk_tier = "HIGH"
        elif p_clinic >= 0.50:
            risk_tier = "MODERATE"
        elif p_clinic >= 0.25:
            risk_tier = "MILD / BORDERLINE"
        else:
            risk_tier = "LOW / NORMAL"

        status_label = (
            "UNCERTAIN — ABSTAIN / NEEDS CLINICAL WORKUP"
            if abstain_triggered
            else (
                "ELEVATED SCREENING SIGNAL (PCOS Risk)"
                if has_pcod
                else "LOW SCREENING SIGNAL (Normal Pattern)"
            )
        )

        # 2. Honest Guideline-Anchored Complication Assessment (zero fake percentages)
        complication_block = self._evaluate_honest_guideline_complications(subject)

        # 3. Rotterdam 2023 Guideline Criteria Cross-Evaluation
        full_norm_df = self.normalize_input(subject, target_features=TIER_SPECS["tier_c"]["features"])
        rotterdam = self._evaluate_rotterdam_criteria(subject, full_norm_df)

        # 4. Recommendations
        recommendations = self._generate_recommendations(has_pcod, abstain_triggered, selected_tier, complication_block, rotterdam)

        # 5. Ground truth concordance (if evaluating benchmark subjects)
        concordance = None
        if ground_truth:
            gt_has_pcod = ground_truth.get("has_pcod", ground_truth.get("pcos_detected"))
            is_det_correct = (has_pcod == bool(gt_has_pcod)) if gt_has_pcod is not None else None
            concordance = {
                "detection_matches_ground_truth": is_det_correct,
                "ground_truth_label": "Positive" if gt_has_pcod else "Negative",
            }

        # 6. Explainable AI (XAI) Feature Attribution
        xai_data = None
        try:
            from src.disease_modules.xai_explainer import XAIExplainer
            explainer = XAIExplainer(self)
            xai_res = explainer.explain(subject, pcos_proba=p_clinic)
            xai_data = xai_res.to_dict()
        except Exception:
            pass

        inference_time_ms = (time.perf_counter() - start_t) * 1000.0
        interval_days = extract_cycle_interval_days(subject)
        bleed_days = extract_bleeding_duration_days(subject)

        return {
            "subject_summary": {
                "age": subject.get("age", subject.get("age_years", "N/A")),
                "bmi": round(float(full_norm_df["BMI"].iloc[0]), 1) if pd.notna(full_norm_df["BMI"].iloc[0]) else "N/A",
                "cycle_interval_days": interval_days if interval_days is not None else "N/A",
                "bleeding_duration_days": bleed_days if bleed_days is not None else "N/A",
                "cycle_length": interval_days if interval_days is not None else "N/A",
                "glucose": subject.get("glucose", subject.get("fasting_glucose", "N/A")),
            },
            "tier_routing": routing_info,
            "pcos_detection": {
                "has_pcod": has_pcod,
                "selected_tier": selected_tier,
                "status_label": status_label,
                "probability_pct": round(p_clinic * 100.0, 1),
                "calibrated_probability_clinic": round(p_clinic, 4),
                "calibrated_probability_population": round(p_pop, 4),
                "cohort_prevalence": round(self.cohort_prevalence, 4),
                "population_prevalence": round(pop_prev, 4),
                "prediction_set": pred_set,
                "conformal_q_hat": round(q_hat, 4),
                "conformal_confidence_level": round(conf_level, 2),
                "conformal_verdict": conformal_verdict,
                "abstain_triggered": abstain_triggered,
                "abstain_reason": abstain_reason,
                "confidence_pct": round(confidence_pct, 1),
                "risk_tier": risk_tier,
                "model_verdict": conformal_verdict,
                "inference_time_ms": round(inference_time_ms, 2),
            },
            "complication_detection": complication_block,
            "rotterdam_guideline_evaluation": rotterdam,
            "xai_attribution": xai_data,
            "clinical_recommendations": recommendations,
            "ground_truth_concordance": concordance,
            "disclaimer": (
                "RESEARCH / RISK-SCREENING PROTOTYPE ONLY — NOT A MEDICAL DEVICE. "
                "Clinic probabilities reflect the 32.7% referral-clinic training prevalence; "
                "population probabilities apply Bayes prior-odds adjustment for ~10% general prevalence. "
                "Clinical diagnosis and treatment must be established by a qualified physician."
            ),
        }

    def _evaluate_rotterdam_criteria(self, subject: Dict[str, Any], row_df: pd.DataFrame) -> Dict[str, Any]:
        """Verify Rotterdam consensus criteria (requires >= 2 of 3 features) strictly on entered inputs."""
        # Criterion 1: Ovulatory Dysfunction (OD)
        cycle_irr = subject.get("cycle_irregular")
        if cycle_irr is None and "menstrual_irregularity" in subject:
            cycle_irr = bool(subject.get("menstrual_irregularity"))
        if cycle_irr is None and row_df is not None and "Cycle(R/I)" in row_df.columns:
            val_ri = row_df["Cycle(R/I)"].iloc[0]
            if pd.notna(val_ri):
                # FIXED: 4/5 = Irregular, 2 = Regular in PCOS_data.csv!
                cycle_irr = (float(val_ri) >= 4.0)

        cycle_interval = extract_cycle_interval_days(subject)

        od_met = False
        od_evidence = []
        if cycle_irr is True:
            od_met = True
            od_evidence.append("Irregular / unpredictable menstrual cycles")
        if cycle_interval is not None:
            if cycle_interval > 35.0:
                od_met = True
                od_evidence.append(f"Oligomenorrhea (cycle interval {cycle_interval:.0f} days > 35 days)")
            elif 15.0 <= cycle_interval < 21.0:
                od_met = True
                od_evidence.append(f"Polymenorrhea (cycle interval {cycle_interval:.0f} days < 21 days)")

        # Criterion 2: Hyperandrogenism (HA)
        ha_met = False
        ha_evidence = []
        if subject.get("hirsutism") or subject.get("hirsutism_present") or subject.get("hair_growth"):
            ha_met = True
            ha_evidence.append("Clinical hirsutism (excessive terminal hair growth)")
        elif row_df is not None and "hair growth(Y/N)" in row_df.columns and pd.notna(row_df["hair growth(Y/N)"].iloc[0]):
            if float(row_df["hair growth(Y/N)"].iloc[0]) >= 0.5:
                ha_met = True
                ha_evidence.append("Clinical hirsutism (excessive hair growth noted)")

        if subject.get("acne") or subject.get("acne_present") or subject.get("pimples"):
            ha_met = True
            ha_evidence.append("Persistent / treatment-resistant acne")
        elif row_df is not None and "Pimples(Y/N)" in row_df.columns and pd.notna(row_df["Pimples(Y/N)"].iloc[0]):
            if float(row_df["Pimples(Y/N)"].iloc[0]) >= 0.5:
                ha_met = True
                ha_evidence.append("Persistent acne vulgaris noted")

        if subject.get("alopecia") or subject.get("hair_loss"):
            ha_met = True
            ha_evidence.append("Female-pattern androgenic alopecia")

        tot_test = subject.get("total_testosterone", subject.get("total_testosterone_ng_dl", subject.get("serum_testosterone_ng_dl", subject.get("testosterone"))))
        if tot_test is not None:
            try:
                tt = float(tot_test)
                if tt >= 55.0:
                    ha_met = True
                    ha_evidence.append(f"Biochemical hyperandrogenemia (Total Testosterone {tt:.1f} ng/dL >= 55 ng/dL)")
            except (TypeError, ValueError):
                pass

        free_test = subject.get("free_testosterone", subject.get("free_testosterone_pg_ml"))
        if free_test is not None:
            try:
                ft = float(free_test)
                if ft >= 4.5:
                    ha_met = True
                    ha_evidence.append(f"Elevated Free Testosterone ({ft:.1f} pg/mL >= 4.5 pg/mL)")
            except (TypeError, ValueError):
                pass

        dheas = subject.get("dheas", subject.get("dhea_s", subject.get("dhea_s_ug_dl", subject.get("dheas_ug_dl"))))
        if dheas is not None:
            try:
                dh = float(dheas)
                if dh >= 350.0:
                    ha_met = True
                    ha_evidence.append(f"Elevated Adrenal Androgen DHEA-S ({dh:.0f} µg/dL >= 350 µg/dL)")
            except (TypeError, ValueError):
                pass

        lh = subject.get("lh", subject.get("lh_miu_ml", subject.get("lh_mIU_ml")))
        fsh = subject.get("fsh", subject.get("fsh_miu_ml", subject.get("fsh_mIU_ml")))
        if lh is not None and fsh is not None:
            try:
                lh_f, fsh_f = float(lh), float(fsh)
                if fsh_f > 0.1 and (lh_f / fsh_f) >= 2.0:
                    ha_met = True
                    ha_evidence.append(f"Elevated LH:FSH ratio ({lh_f / fsh_f:.1f}:1)")
            except (TypeError, ValueError):
                pass

        # Criterion 3: Polycystic Ovarian Morphology (PCOM)
        pcom_met = False
        pcom_evidence = []
        fl = subject.get("follicles_l", subject.get("follicles_left"))
        fr = subject.get("follicles_r", subject.get("follicles_right"))
        f_count = subject.get("follicle_count", subject.get("ultrasound_follicle_count"))
        f_vals = []
        for fv in (fl, fr, f_count):
            if fv is not None:
                try:
                    f_vals.append(float(fv))
                except (TypeError, ValueError):
                    pass
        if not f_vals and row_df is not None:
            for col_f in ("Follicle No. (L)", "Follicle No. (R)"):
                if col_f in row_df.columns and pd.notna(row_df[col_f].iloc[0]):
                    f_vals.append(float(row_df[col_f].iloc[0]))
        if f_vals and max(f_vals) >= 12.0:
            pcom_met = True
            pcom_evidence.append(f"Ultrasonographic follicle density: {max(f_vals):.0f} follicles in single ovary (>= 12–20 threshold)")

        ov_vol = subject.get("ovarian_volume", subject.get("ovarian_volume_cm3"))
        if ov_vol is not None:
            m = re.search(r"(\d+(\.\d+)?)", str(ov_vol))
            if m and float(m.group(1)) >= 10.0:
                pcom_met = True
                pcom_evidence.append(f"Ovarian volume {float(m.group(1)):.1f} cm³ >= 10.0 cm³ PCOM threshold")

        amh = subject.get("amh", subject.get("amh_ng_ml"))
        if amh is not None:
            try:
                amh_f = float(amh)
                if amh_f >= 5.0:
                    pcom_met = True
                    pcom_evidence.append(f"Elevated AMH ({amh_f:.1f} ng/mL >= 5.0 ng/mL PCOM surrogate in adults per 2023 Guideline)")
            except (TypeError, ValueError):
                pass

        criteria_count = int(od_met) + int(ha_met) + int(pcom_met)
        guideline_confirmed = (criteria_count >= 2)

        if od_met and ha_met and pcom_met:
            phenotype = "Phenotype A (Classic / Full)"
            desc = "All three Rotterdam criteria present: Ovulatory Dysfunction, Hyperandrogenism, and PCOM."
        elif od_met and ha_met and not pcom_met:
            phenotype = "Phenotype B (Classic Non-PCOM)"
            desc = "Ovulatory dysfunction and hyperandrogenism without documented PCOM."
        elif not od_met and ha_met and pcom_met:
            phenotype = "Phenotype C (Ovulatory PCOS)"
            desc = "Hyperandrogenism and PCOM with preserved regular cycles."
        elif od_met and not ha_met and pcom_met:
            phenotype = "Phenotype D (Non-Hyperandrogenic)"
            desc = "Ovulatory dysfunction and PCOM without clinical/biochemical hyperandrogenism."
        elif criteria_count == 1:
            phenotype = "Incomplete / Subclinical Criteria (1/3 Features Met)"
            desc = "1 Rotterdam feature noted; insufficient alone for Rotterdam threshold."
        else:
            phenotype = "Normal Physiological Homeostasis"
            desc = "0/3 Rotterdam criteria met on currently entered data."

        return {
            "rotterdam_criteria_met_count": f"{criteria_count}/3",
            "clinical_summary": f"{criteria_count}/3 Rotterdam Criteria Met",
            "guideline_confirmed_pcos": guideline_confirmed,
            "phenotype": phenotype,
            "phenotype_description": desc,
            "criteria_breakdown": {
                "ovulatory_dysfunction": {"met": od_met, "evidence": od_evidence or ["Not met / no ovulatory dysfunction entered"]},
                "hyperandrogenism": {"met": ha_met, "evidence": ha_evidence or ["Not met / no hyperandrogenism entered"]},
                "polycystic_ovary_morphology": {"met": pcom_met, "evidence": pcom_evidence or ["Not met / no PCOM imaging or elevated AMH entered"]},
            },
        }

    def _generate_recommendations(
        self,
        has_pcod: bool,
        abstain_triggered: bool,
        selected_tier: str,
        complication_block: Dict[str, Any],
        rotterdam: Dict[str, Any],
    ) -> List[str]:
        recs = []
        if abstain_triggered:
            if selected_tier == "tier_a":
                recs.append(
                    "Screening result is UNCERTAIN at Tier A (non-invasive). Discuss targeted follow-up blood tests "
                    "(AMH, LH/FSH, TSH, Prolactin) or pelvic ultrasound with a gynecologist/endocrinologist."
                )
            elif selected_tier == "tier_b":
                recs.append(
                    "Screening result remains UNCERTAIN after blood hormone labs (Tier B). Discuss pelvic ultrasound "
                    "morphology assessment with a gynecologist."
                )
            else:
                recs.append("Borderline Tier C screening profile — defer diagnostic interpretation to a qualified physician.")

        domains = complication_block.get("domains", {})
        if domains.get("cycle_complication", {}).get("severity_tier") == "HIGH":
            recs.append("PROMPT SAFETY REVIEW: Prolonged amenorrhea (>= 90 days) requires gynecological evaluation for endometrial protection (ACOG / 2023 PCOS Guideline).")
        if domains.get("glycemic_complication", {}).get("detected"):
            recs.append("Glycemic elevation noted on entered labs: discuss fasting HbA1c, fasting insulin / HOMA-IR, or 75g OGTT with your physician.")
        if domains.get("cardiovascular_complication", {}).get("detected"):
            recs.append("Elevated blood pressure noted: confirm with standardized repeat readings and discuss fasting lipid screening.")

        if not has_pcod and not abstain_triggered:
            recs.append("Low screening probability on currently entered data. Maintain routine preventive care and track any future cycle or symptom changes.")
        else:
            recs.append("Bring entered labs and cycle logs to an endocrinologist or gynecologist for formal diagnostic evaluation.")
        return recs


def print_formatted_result(result: Dict[str, Any]):
    """Print transparent clinical screening evaluation to terminal."""
    pcos = result["pcos_detection"]
    comp = result["complication_detection"]
    rot = result["rotterdam_guideline_evaluation"]
    subj = result["subject_summary"]

    print("\n" + "=" * 80)
    print("         ENDO-TWIN NEXUS V12.0 — CALIBRATED RISK SCREENING REPORT         ")
    print("=" * 80)
    print(
        f"\n[SUBJECT] Age: {subj['age']} | BMI: {subj['bmi']} | "
        f"Cycle Interval: {subj['cycle_interval_days']}d | Bleeding: {subj['bleeding_duration_days']}d | Glucose: {subj['glucose']}"
    )
    print(f"[TIER ROUTED] {pcos['selected_tier'].upper()} | Conformal Verdict: {pcos['conformal_verdict']} | Prediction Set: {pcos['prediction_set']}")
    print(
        f"  Clinic Calibrated Risk (32.7% prev):     {pcos['calibrated_probability_clinic']*100:.1f}%\n"
        f"  Population Calibrated Risk (10.0% prev): {pcos['calibrated_probability_population']*100:.1f}%"
    )
    print(f"  Rotterdam Criteria: {rot['rotterdam_criteria_met_count']} — {rot['phenotype']}")
    print(f"  Complications: {comp['overall_complication_burden']}")
    for cid, c_data in comp["domains"].items():
        print(f"    • {c_data['name']}: {c_data['severity_tier']} ({c_data['description']})")
    print("=" * 80 + "\n")


def run_benchmark_cases():
    predictor = PCOSAIPredictor()
    total_cases = len(BENCHMARK_SUBJECTS)
    correct_cases = 0
    for case_id, case_info in BENCHMARK_SUBJECTS.items():
        print(f"\n>>> EVALUATING TEST SUBJECT: {case_id}")
        res = predictor.predict(case_info["data"], ground_truth=case_info["expected"])
        print_formatted_result(res)
        if res.get("ground_truth_concordance", {}).get("detection_matches_ground_truth") is True:
            correct_cases += 1
    print(f"BENCHMARK RESULTS: {correct_cases}/{total_cases} CONCORDANT")


def main():
    parser = argparse.ArgumentParser(description="ENDO-TWIN NEXUS V12.0 — Tier-Routed PCOS Screening Inference")
    parser.add_argument("--benchmark", action="store_true", help="Run standard benchmark test subjects")
    parser.add_argument("--subject", type=str, help="JSON string representing test subject features")
    parser.add_argument("--file", type=str, help="Path to JSON file with test subject features")
    args = parser.parse_args()

    if args.subject:
        predictor = PCOSAIPredictor()
        print_formatted_result(predictor.predict(json.loads(args.subject)))
    elif args.file:
        predictor = PCOSAIPredictor()
        with open(args.file, "r", encoding="utf-8") as f:
            print_formatted_result(predictor.predict(json.load(f)))
    else:
        run_benchmark_cases()


if __name__ == "__main__":
    main()
