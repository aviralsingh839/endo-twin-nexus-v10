"""Leakage-Free Clinical PCOS Preprocessor, Feature Engineering & Deduplication Utilities.

Provides:
1. Canonical Tier A / B / C raw clinical feature definitions (aligned with PCOS_data.csv).
2. `ClinicalPCOSPreprocessor` — scikit-learn `BaseEstimator, TransformerMixin` designed to
   run STRICTLY inside `sklearn.pipeline.Pipeline` during cross-validation and production:
   - Coerces corrupted text strings (e.g., `"a"` in `AMH(ng/mL)`) to `NaN`.
   - Winsorizes physiologically impossible CSV typos (`LH = 2018`, `FSH = 5052`,
     `Vit D3 = 6014.66`, `BP _Systolic = 12`, `BP _Diastolic = 8`, `Pulse rate = 13`)
     using training-fold quantiles `[0.5%, 99.0%]` guarded by fixed physiological caps
     (zero test-fold leakage).
   - Creates clean, biologically meaningful endocrine & anthropometric engineered features:
     * `cycle_irregular_bin` (`1.0` if `Cycle(R/I) >= 4` else `0.0`, NaN-preserving)
     * `androgen_symptom_burden` (count of hirsutism, acne, hair loss, skin darkening)
     * `bmi_x_whr` (`BMI * Waist:Hip Ratio`)
     * `pulse_pressure` (`BP _Systolic (mmHg) - BP _Diastolic (mmHg)`)
     * `log1p_amh` (`log1p(clip(AMH, 0, None))`)
     * `log1p_lh_fsh_ratio` (`log1p(LH / max(FSH, 0.5))`)
     * `follicle_total` and `follicle_max` (when bilateral ultrasound follicle counts exist)
3. `bayes_prior_odds_adjust` — exact Bayes prior-odds shift from clinic prevalence (~32.7%)
   to general population screening prevalence (~10%).
4. `deduplicate_pcos_patients` & `drop_noisy_pcos_columns` — prevents duplicate-cohort
   leakage across GitHub mirrors of the 541-patient Kerala PCOS cohort and removes
   medically irrelevant confounders and untrained phantom wearable columns.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

# ==============================================================================
# CANONICAL CLINICAL TIER DEFINITIONS (ZERO TARGET LEAKAGE)
# ==============================================================================

TIER_A_FEATURES: List[str] = [
    "Age (yrs)",
    "BMI",
    "Pulse rate(bpm)",
    "BP _Systolic (mmHg)",
    "BP _Diastolic (mmHg)",
    "Waist:Hip Ratio",
    "Cycle(R/I)",
    "Cycle length(days)",  # Menstrual bleeding duration (median 5d, max 12d in PCOS_data.csv)
    "hair growth(Y/N)",
    "Pimples(Y/N)",
    "Hair loss(Y/N)",
    "Skin darkening (Y/N)",
    "Weight gain(Y/N)",
    "Reg.Exercise(Y/N)",
    "Fast food (Y/N)",
]

TIER_B_LABS: List[str] = [
    "AMH(ng/mL)",
    "LH(mIU/mL)",
    "FSH(mIU/mL)",
    "TSH (mIU/L)",
    "PRL(ng/mL)",
    "RBS(mg/dl)",
    "Vit D3 (ng/mL)",
]

TIER_C_ULTRASOUND: List[str] = [
    "Follicle No. (L)",
    "Follicle No. (R)",
    "Endometrium (mm)",
]

TIER_SPECS: Dict[str, Dict[str, Any]] = {
    "tier_a": {
        "tier_name": "Tier A: Non-Invasive Screening (Symptoms + Vitals)",
        "description": "Non-invasive screening using symptoms, BMI/WHR, and Pulse/BP. Zero blood draws or ultrasound.",
        "feasibility": "Digital Check-in + Vitals (No Labs / No Ultrasound)",
        "features": TIER_A_FEATURES,
    },
    "tier_b": {
        "tier_name": "Tier B: Tier A + Blood Hormone Panel",
        "description": "Tier A features plus cleaned serum endocrine labs (AMH, LH, FSH, LH/FSH, TSH, PRL, RBS, Vit D3).",
        "feasibility": "Clinical Check-in + Blood Hormone Panel",
        "features": TIER_A_FEATURES + TIER_B_LABS,
    },
    "tier_c": {
        "tier_name": "Tier C: Tier B + Ultrasound Morphology",
        "description": "Tier B features plus pelvic/transvaginal ultrasound bilateral follicle counts and endometrium.",
        "feasibility": "Full Specialist Diagnostic Workup",
        "features": TIER_A_FEATURES + TIER_B_LABS + TIER_C_ULTRASOUND,
    },
}

# Binary (0/1) columns that must NEVER be quantile-winsorized
BINARY_YN_COLUMNS = {
    "hair growth(Y/N)",
    "Pimples(Y/N)",
    "Hair loss(Y/N)",
    "Skin darkening (Y/N)",
    "Weight gain(Y/N)",
    "Reg.Exercise(Y/N)",
    "Fast food (Y/N)",
    "Pregnant(Y/N)",
}

# Medically irrelevant / confounder columns & untrained phantom wearable columns
NOISY_CONFOUNDER_COLUMNS = {
    "Blood Group",
    "Marraige Status (Yrs)",
    "Marriage Status (Yrs)",
    "I beta-HCG(mIU/mL)",
    "II beta-HCG(mIU/mL)",
    "II    beta-HCG(mIU/mL)",
    "beta-HCG(mIU/mL)",
    "Sl. No",
    "Sl. No.",
}

PHANTOM_WEARABLE_COLUMNS = {
    "hrv_rmssd_ms",
    "rmssd_ms",
    "skin_temp_c",
    "gsr_tonic",
    "activity_level",
    "spo2_pct",
    "steps",
    "stress_index",
    "autonomic_sympathetic_ratio",
}

# Fixed domain-knowledge physiological sanity bounds (applied ONLY as outer guard
# before computing training-fold quantiles so absurd CSV typos like LH=2018 or
# Vit D3=6014.66 cannot distort training quantiles, with zero test leakage).
PHYSIOLOGICAL_SANITY_BOUNDS: Dict[str, Tuple[float, float]] = {
    "Age (yrs)": (12.0, 65.0),
    "BMI": (12.0, 65.0),
    "Pulse rate(bpm)": (35.0, 180.0),
    "BP _Systolic (mmHg)": (70.0, 220.0),
    "BP _Diastolic (mmHg)": (40.0, 140.0),
    "Waist:Hip Ratio": (0.55, 1.35),
    "Cycle length(days)": (0.0, 14.0),  # Bleeding duration in days
    "AMH(ng/mL)": (0.01, 40.0),
    "LH(mIU/mL)": (0.01, 100.0),
    "FSH(mIU/mL)": (0.05, 150.0),
    "TSH (mIU/L)": (0.01, 50.0),
    "PRL(ng/mL)": (0.5, 200.0),
    "RBS(mg/dl)": (40.0, 400.0),
    "Vit D3 (ng/mL)": (0.5, 150.0),
    "Follicle No. (L)": (0.0, 60.0),
    "Follicle No. (R)": (0.0, 60.0),
    "Endometrium (mm)": (0.5, 30.0),
}

ANDROGEN_SYMPTOM_COLS: List[str] = [
    "hair growth(Y/N)",
    "Pimples(Y/N)",
    "Hair loss(Y/N)",
    "Skin darkening (Y/N)",
]


class ClinicalPCOSPreprocessor(BaseEstimator, TransformerMixin):
    """Fold-isolated clinical data cleaner and endocrine feature engineer.

    All quantile winsorization bounds are fitted strictly inside `fit(X_train)` and
    applied verbatim during `transform(X_test)` so zero test-fold information leaks.
    """

    def __init__(
        self,
        feature_names: Optional[Sequence[str]] = None,
        lower_quantile: float = 0.005,
        upper_quantile: float = 0.990,
        as_dataframe: bool = False,
    ):
        self.feature_names = feature_names
        self.lower_quantile = lower_quantile
        self.upper_quantile = upper_quantile
        self.as_dataframe = as_dataframe

    def _to_dataframe(self, X: Union[pd.DataFrame, np.ndarray]) -> pd.DataFrame:
        if isinstance(X, pd.DataFrame):
            df = X.copy()
            df.columns = [str(c).strip() for c in df.columns]
            if hasattr(self, "input_columns_") and self.input_columns_:
                # Ensure exact column order and fill any missing columns with NaN
                for col in self.input_columns_:
                    if col not in df.columns:
                        df[col] = np.nan
                df = df[self.input_columns_]
            return df

        arr = np.asarray(X, dtype=object)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        cols = getattr(self, "input_columns_", None) or self.feature_names
        if cols is None or len(cols) != arr.shape[1]:
            cols = [f"f_{i}" for i in range(arr.shape[1])]
        return pd.DataFrame(arr, columns=list(cols))

    @staticmethod
    def _coerce_numeric_frame(df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        for col in df.columns:
            out[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
        return out

    def fit(self, X: Union[pd.DataFrame, np.ndarray], y: Any = None) -> "ClinicalPCOSPreprocessor":
        """Fit winsorization bounds strictly on training fold X."""
        if isinstance(X, pd.DataFrame):
            self.input_columns_ = [str(c).strip() for c in X.columns]
        elif self.feature_names is not None:
            self.input_columns_ = [str(c).strip() for c in self.feature_names]
        else:
            arr = np.asarray(X)
            n_cols = arr.shape[1] if arr.ndim > 1 else len(arr)
            self.input_columns_ = [f"f_{i}" for i in range(n_cols)]

        df = self._coerce_numeric_frame(self._to_dataframe(X))
        self.clip_bounds_: Dict[str, Tuple[float, float]] = {}

        for col in self.input_columns_:
            if col in BINARY_YN_COLUMNS or col == "Cycle(R/I)":
                continue
            series = df[col].dropna()
            if series.empty:
                continue

            # Guard quantile estimation against absurd CSV typos using fixed domain sanity limits
            phys_bounds = PHYSIOLOGICAL_SANITY_BOUNDS.get(col)
            if phys_bounds is not None:
                p_lo, p_hi = phys_bounds
                valid_phys = series[(series >= p_lo) & (series <= p_hi)]
                ref_series = valid_phys if len(valid_phys) >= 5 else series
            else:
                p_lo, p_hi = -np.inf, np.inf
                ref_series = series

            q_lo = float(ref_series.quantile(self.lower_quantile))
            q_hi = float(ref_series.quantile(self.upper_quantile))

            # Combine training-fold quantiles with fixed physiological outer guard
            bound_lo = max(p_lo, q_lo) if np.isfinite(p_lo) else q_lo
            bound_hi = min(p_hi, q_hi) if np.isfinite(p_hi) else q_hi
            if bound_lo > bound_hi:
                bound_lo, bound_hi = q_lo, q_hi

            self.clip_bounds_[col] = (float(bound_lo), float(bound_hi))

        # Record exact output feature schema
        sample_df = self._transform_dataframe(df.iloc[:1].copy())
        self.output_columns_: List[str] = list(sample_df.columns)
        return self

    def _transform_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        cleaned = pd.DataFrame(index=df.index)

        # 1. Clean & clip raw columns using training-fold bounds
        for col in self.input_columns_:
            s = df[col].astype(float).copy()
            if col == "Cycle(R/I)":
                # Replace raw {2=Regular, 4/5=Irregular} with clean binary cycle_irregular_bin
                # Preserves NaN so training-fold imputer handles missingness cleanly.
                cleaned["cycle_irregular_bin"] = np.where(
                    s.isna(), np.nan, np.where(s >= 4.0, 1.0, 0.0)
                )
            elif col in BINARY_YN_COLUMNS:
                cleaned[col] = np.where(s.isna(), np.nan, np.where(s >= 0.5, 1.0, 0.0))
            else:
                if col in self.clip_bounds_:
                    lo, hi = self.clip_bounds_[col]
                    s = s.clip(lower=lo, upper=hi)
                cleaned[col] = s

        # 2. Biologically meaningful, leak-free engineered features
        # (a) Androgen symptom burden (0-4 count; NaN only if all 4 symptoms missing)
        avail_androg = [c for c in ANDROGEN_SYMPTOM_COLS if c in cleaned.columns]
        if avail_androg:
            sub_a = cleaned[avail_androg]
            all_missing = sub_a.isna().all(axis=1)
            burden = sub_a.fillna(0.0).sum(axis=1)
            cleaned["androgen_symptom_burden"] = np.where(all_missing, np.nan, burden)

        # (b) Central adiposity interaction: BMI * Waist:Hip Ratio
        if "BMI" in cleaned.columns and "Waist:Hip Ratio" in cleaned.columns:
            cleaned["bmi_x_whr"] = cleaned["BMI"] * cleaned["Waist:Hip Ratio"]

        # (c) Pulse pressure: SBP - DBP
        if "BP _Systolic (mmHg)" in cleaned.columns and "BP _Diastolic (mmHg)" in cleaned.columns:
            cleaned["pulse_pressure"] = cleaned["BP _Systolic (mmHg)"] - cleaned["BP _Diastolic (mmHg)"]

        # (d) Log-transformed AMH (handles right-skewed AMH distribution cleanly)
        if "AMH(ng/mL)" in cleaned.columns:
            amh_vals = cleaned["AMH(ng/mL)"].to_numpy(dtype=float)
            cleaned["log1p_amh"] = np.where(
                np.isnan(amh_vals), np.nan, np.log1p(np.clip(amh_vals, 0.0, None))
            )

        # (e) Log-transformed LH / max(FSH, 0.5) ratio (prevents division-by-zero blowup)
        if "LH(mIU/mL)" in cleaned.columns and "FSH(mIU/mL)" in cleaned.columns:
            lh_vals = cleaned["LH(mIU/mL)"].to_numpy(dtype=float)
            fsh_vals = cleaned["FSH(mIU/mL)"].to_numpy(dtype=float)
            valid = (~np.isnan(lh_vals)) & (~np.isnan(fsh_vals))
            ratio = np.zeros_like(lh_vals, dtype=float)
            ratio[valid] = np.clip(lh_vals[valid], 0.0, None) / np.maximum(fsh_vals[valid], 0.5)
            cleaned["log1p_lh_fsh_ratio"] = np.where(valid, np.log1p(ratio), np.nan)

        # (f) Bilateral ultrasound follicle morphology summary (Tier C only)
        if "Follicle No. (L)" in cleaned.columns and "Follicle No. (R)" in cleaned.columns:
            fl = cleaned["Follicle No. (L)"].to_numpy(dtype=float)
            fr = cleaned["Follicle No. (R)"].to_numpy(dtype=float)
            both_nan = np.isnan(fl) & np.isnan(fr)
            fl_safe = np.where(np.isnan(fl), fr, fl)
            fr_safe = np.where(np.isnan(fr), fl, fr)
            cleaned["follicle_total"] = np.where(both_nan, np.nan, fl_safe + fr_safe)
            cleaned["follicle_max"] = np.where(both_nan, np.nan, np.maximum(fl_safe, fr_safe))

        return cleaned

    def transform(self, X: Union[pd.DataFrame, np.ndarray]) -> Union[pd.DataFrame, np.ndarray]:
        """Apply training-fold cleaning, winsorization, and endocrine feature engineering."""
        if not hasattr(self, "clip_bounds_"):
            raise RuntimeError("ClinicalPCOSPreprocessor must be fitted before transform().")
        df = self._coerce_numeric_frame(self._to_dataframe(X))
        out_df = self._transform_dataframe(df)
        if self.as_dataframe:
            return out_df
        return out_df.to_numpy(dtype=float)

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        if not hasattr(self, "output_columns_"):
            raise RuntimeError("ClinicalPCOSPreprocessor must be fitted before get_feature_names_out().")
        return np.asarray(self.output_columns_, dtype=object)


# ==============================================================================
# REAL-WORLD PREVALENCE CALIBRATION (BAYES PRIOR-ODDS SHIFT)
# ==============================================================================

def bayes_prior_odds_adjust(
    prob_cohort: Union[float, np.ndarray],
    cohort_prevalence: float = 177.0 / 541.0,
    target_prevalence: float = 0.10,
) -> Union[float, np.ndarray]:
    """Adjust calibrated clinic probability to general population prevalence via Bayes odds shift.

    P_pop = (P_clinic * (pi_pop / pi_clinic)) /
            (P_clinic * (pi_pop / pi_clinic) + (1 - P_clinic) * ((1 - pi_pop) / (1 - pi_clinic)))
    """
    is_scalar = np.isscalar(prob_cohort)
    p = np.clip(np.asarray(prob_cohort, dtype=float), 1e-6, 1.0 - 1e-6)
    pi_c = float(np.clip(cohort_prevalence, 1e-4, 1.0 - 1e-4))
    pi_t = float(np.clip(target_prevalence, 1e-4, 1.0 - 1e-4))

    num = p * (pi_t / pi_c)
    den = num + (1.0 - p) * ((1.0 - pi_t) / (1.0 - pi_c))
    adjusted = np.clip(num / np.maximum(den, 1e-12), 1e-6, 1.0 - 1e-6)
    if is_scalar:
        return float(adjusted)
    return adjusted


# ==============================================================================
# DUPLICATE-COHORT DEDUPLICATION & NOISY COLUMN REMOVAL
# ==============================================================================

_SIGNATURE_COLS: List[str] = [
    "Age (yrs)",
    "Weight (Kg)",
    "Height(Cm)",
    "BMI",
    "Cycle(R/I)",
    "Cycle length(days)",
    "FSH(mIU/mL)",
    "LH(mIU/mL)",
    "Follicle No. (L)",
    "Follicle No. (R)",
    "PCOS (Y/N)",
]


def _row_clinical_fingerprint(row: pd.Series, cols: List[str]) -> str:
    """Create a deterministic normalized clinical signature for patient deduplication."""
    parts: List[str] = []
    non_empty = 0
    for c in cols:
        val = row.get(c)
        num = pd.to_numeric(val, errors="coerce")
        if pd.notna(num):
            parts.append(f"{c}={round(float(num), 2)}")
            non_empty += 1
        else:
            parts.append(f"{c}=NA")
    if non_empty < 3:
        # Preserve sparse records (e.g. text reports with few overlapping columns) using source/name
        src_hint = str(row.get("source_report", row.get("patient_name", row.get("Patient File No.", ""))))
        parts.append(f"src={src_hint}")
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]


def deduplicate_pcos_patients(df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
    """Enforce patient-level deduplication across mirrors of the 541-patient Kerala cohort.

    Prevents duplicate rows from `ranilakshmi`, `smritig19`, `KiruthikaJanakiraman`,
    and local `PCOS_data.csv` from leaking across train and test splits.

    Returns:
        (deduplicated_df, num_duplicates_removed)
    """
    if df.empty:
        return df.copy(), 0

    work = df.copy()
    work.columns = [str(c).strip() for c in work.columns]
    avail_sig_cols = [c for c in _SIGNATURE_COLS if c in work.columns]

    # Prefer rows with fewer missing values (e.g., master table with AMH filled) when deduplicating
    work["_non_null_count"] = work.notna().sum(axis=1)
    work = work.sort_values(by="_non_null_count", ascending=False, kind="mergesort")

    # 1. Deduplicate by clinical physiological fingerprint (catches identical patients across mirrors)
    if avail_sig_cols:
        fingerprints = work.apply(lambda r: _row_clinical_fingerprint(r, avail_sig_cols), axis=1)
        work["_patient_fingerprint"] = fingerprints
        before = len(work)
        work = work.drop_duplicates(subset=["_patient_fingerprint"], keep="first")
        removed_fp = before - len(work)
    else:
        removed_fp = 0

    # 2. Also deduplicate by numeric Patient File No. when coming from Kaggle Kerala mirrors
    removed_id = 0
    if "Patient File No." in work.columns:
        pf_num = pd.to_numeric(work["Patient File No."], errors="coerce")
        has_num_id = pf_num.notna()
        if has_num_id.any():
            before_id = len(work)
            df_num_id = work.loc[has_num_id].copy()
            df_num_id["_pf_num_key"] = pf_num.loc[has_num_id].astype(int)
            df_num_id = df_num_id.drop_duplicates(subset=["_pf_num_key"], keep="first").drop(columns=["_pf_num_key"])
            df_non_num = work.loc[~has_num_id].copy()
            work = pd.concat([df_num_id, df_non_num], ignore_index=True)
            removed_id = before_id - len(work)

    work = work.drop(columns=[c for c in ("_non_null_count", "_patient_fingerprint") if c in work.columns])
    work = work.reset_index(drop=True)
    return work, int(removed_fp + removed_id)


def drop_noisy_pcos_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Drop medically irrelevant confounder columns and untrained phantom wearable columns."""
    out = df.copy()
    drop_lower = {c.lower().strip() for c in (NOISY_CONFOUNDER_COLUMNS | PHANTOM_WEARABLE_COLUMNS)}
    cols_to_drop = [
        c for c in out.columns
        if str(c).strip().lower() in drop_lower
        or "beta-hcg" in str(c).strip().lower()
        or "marraige" in str(c).strip().lower()
        or "marriage" in str(c).strip().lower()
        or str(c).strip().lower() == "blood group"
    ]
    if cols_to_drop:
        out = out.drop(columns=cols_to_drop, errors="ignore")
    return out
