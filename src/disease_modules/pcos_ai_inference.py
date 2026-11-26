"""PCOS / PCOD AI Inference Engine & Test Subject Diagnostic Evaluator.

Provides production-ready inference for:
1. Core PCOS / PCOD Condition Detection (Voting Ensemble: HistGradientBoosting + Random Forest + Logistic Regression).
2. 5 Complication Detection Models (Glycemic/Insulin Resistance, Cardiovascular, Metabolic/Adiposity, Endometrial, Autonomic).
3. 2023 International Evidence-Based Guideline & Rotterdam Consensus cross-validation.
4. Flexible input dictionary handling with automatic feature normalization and imputer fallback.
5. Interactive CLI, batch benchmarking, and Python API.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd

MODEL_PATH = ROOT / "models" / "trained" / "pcos_ensemble_v9.joblib"
MANIFEST_PATH = ROOT / "models" / "trained" / "model_manifest.json"

# Feature Aliases Mapping to standard 41 training column names
FEATURE_ALIASES: Dict[str, List[str]] = {
    "Age (yrs)": ["age", "age_years", "age_yrs", "patient_age"],
    "Weight (Kg)": ["weight", "weight_kg", "body_weight", "wt"],
    "Height(Cm)": ["height", "height_cm", "ht"],
    "BMI": ["bmi", "body_mass_index"],
    "Blood Group": ["blood_group", "blood_type", "bg"],
    "Pulse rate(bpm)": ["pulse", "pulse_rate", "pulse_rate_bpm", "heart_rate", "hr", "hr_bpm"],
    "RR (breaths/min)": ["rr", "respiratory_rate", "respiration_rate", "breaths_min"],
    "Hb(g/dl)": ["hb", "hemoglobin", "haemoglobin", "hb_g_dl"],
    "Cycle(R/I)": ["cycle", "cycle_type", "cycle_regularity", "cycle_irregular"],
    "Cycle length(days)": ["cycle_length", "cycle_length_days", "length_days", "usual_cycle_length_days"],
    "Marraige Status (Yrs)": ["marriage_years", "marriage_duration", "years_married"],
    "Pregnant(Y/N)": ["pregnant", "is_pregnant", "pregnancy"],
    "No. of abortions": ["abortions", "num_abortions", "miscarriages"],
    "I beta-HCG(mIU/mL)": ["beta_hcg_1", "hcg_1", "beta_hcg"],
    "II beta-HCG(mIU/mL)": ["beta_hcg_2", "hcg_2"],
    "FSH(mIU/mL)": ["fsh", "fsh_level", "fsh_miu_ml"],
    "LH(mIU/mL)": ["lh", "lh_level", "lh_miu_ml"],
    "FSH/LH": ["fsh_lh_ratio", "fsh_to_lh", "fsh_lh"],
    "Hip(inch)": ["hip", "hip_inch", "hip_circumference"],
    "Waist(inch)": ["waist", "waist_inch", "waist_circumference"],
    "Waist:Hip Ratio": ["whr", "waist_hip_ratio", "waist_to_hip"],
    "TSH (mIU/L)": ["tsh", "tsh_level", "thyroid_stimulating_hormone"],
    "AMH(ng/mL)": ["amh", "amh_level", "anti_mullerian_hormone"],
    "PRL(ng/mL)": ["prl", "prolactin"],
    "Vit D3 (ng/mL)": ["vit_d", "vit_d3", "vitamin_d", "vitamin_d3"],
    "PRG(ng/mL)": ["prg", "progesterone"],
    "RBS(mg/dl)": ["rbs", "glucose", "fasting_glucose", "blood_glucose", "blood_sugar", "glucose_mg_dl"],
    "Weight gain(Y/N)": ["weight_gain", "unexplained_weight_gain", "weight_increase"],
    "hair growth(Y/N)": ["hair_growth", "hirsutism", "excess_hair", "facial_hair"],
    "Skin darkening (Y/N)": ["skin_darkening", "acanthosis_nigricans", "dark_patches", "neck_darkening"],
    "Hair loss(Y/N)": ["hair_loss", "alopecia", "thinning_hair", "scalp_hair_loss"],
    "Pimples(Y/N)": ["pimples", "acne", "severe_acne"],
    "Fast food (Y/N)": ["fast_food", "junk_food", "processed_food"],
    "Reg.Exercise(Y/N)": ["exercise", "regular_exercise", "active_lifestyle", "physical_activity"],
    "BP _Systolic (mmHg)": ["sbp", "systolic_bp", "systolic", "bp_sys"],
    "BP _Diastolic (mmHg)": ["dbp", "diastolic_bp", "diastolic", "bp_dia"],
    "Follicle No. (L)": ["follicles_l", "follicles_left", "follicle_count_left"],
    "Follicle No. (R)": ["follicles_r", "follicles_right", "follicle_count_right"],
    "Avg. F size (L) (mm)": ["follicle_size_l", "avg_f_size_l"],
    "Avg. F size (R) (mm)": ["follicle_size_r", "avg_f_size_r"],
    "Endometrium (mm)": ["endometrium", "endometrial_thickness", "endometrium_mm"],
    "hrv_rmssd_ms": ["hrv", "rmssd", "rmssd_ms", "hrv_rmssd"],
    "skin_temp_c": ["temp", "skin_temp", "temperature", "temp_c"],
    "gsr_tonic": ["gsr", "gsr_tonic", "gsr_tonic_us", "galvanic_skin_response"],
    "activity_level": ["activity", "motion", "steps", "activity_level"],
    "spo2_pct": ["spo2", "blood_oxygen", "oxygen_saturation", "spo2_pct"],
}

# Standard Benchmark Test Cases
BENCHMARK_SUBJECTS: Dict[str, Dict[str, Any]] = {
    "PCOS_Phenotype_A_Severe": {
        "description": "24-year-old with classic severe PCOS: irregular cycle (48d), hirsutism, acne, high AMH (7.8 ng/mL), 15 follicles per ovary, elevated glucose (116 mg/dL), and BMI 28.4 kg/m².",
        "data": {
            "age": 24,
            "weight": 72.0,
            "height": 159.0,
            "bmi": 28.4,
            "cycle_irregular": True,
            "cycle_length": 48,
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
        "description": "25-year-old healthy subject with regular 28-day cycle, normal BMI (20.5), no hirsutism, 5 follicles per ovary, normal fasting glucose (84 mg/dL), and normal vitals.",
        "data": {
            "age": 25,
            "weight": 54.0,
            "height": 162.0,
            "bmi": 20.5,
            "cycle_irregular": False,
            "cycle_length": 28,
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
        "description": "22-year-old lean subject (BMI 20.2) with ovulatory PCOS: regular cycle (29d) but severe hirsutism, acne, elevated AMH (6.5 ng/mL), and polycystic ovaries (14 follicles).",
        "data": {
            "age": 22,
            "weight": 51.0,
            "height": 159.0,
            "bmi": 20.2,
            "cycle_irregular": False,
            "cycle_length": 29,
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
        "description": "27-year-old with metabolic PCOS: amenorrhea (cycle 58d), acanthosis nigricans, BMI 31.2 kg/m², elevated fasting blood sugar (128 mg/dL), and resting heart rate 86 bpm.",
        "data": {
            "age": 27,
            "weight": 83.0,
            "height": 163.0,
            "bmi": 31.2,
            "cycle_irregular": True,
            "cycle_length": 58,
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


class PCOSAIPredictor:
    """Production predictor loading the trained ensemble model bundle."""

    def __init__(self, model_file: Optional[Path] = None):
        self.model_path = Path(model_file) if model_file else MODEL_PATH
        self._bundle: Optional[Dict[str, Any]] = None
        self._load_model()

    def _load_model(self):
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Trained model not found at {self.model_path}. Run 'python src/train_models.py' first."
            )
        self._bundle = joblib.load(self.model_path)
        self.detection_pipeline = self._bundle["detection_pipeline"]
        self.complication_pipelines = self._bundle["complication_pipelines"]
        self.feature_cols = self._bundle["feature_cols"]
        self.metrics = self._bundle.get("metrics", {})

    def normalize_input(self, raw_input: Dict[str, Any]) -> pd.DataFrame:
        """Map user-supplied input dictionary to the exact 41 feature DataFrame."""
        flat_input: Dict[str, Any] = {}
        for k, v in raw_input.items():
            flat_input[str(k).strip().lower()] = v

        mapped_record: Dict[str, Any] = {}

        # 1. Handle composite helper fields
        # Direct follicle count splitting
        if "follicles" in flat_input or "follicle_count" in flat_input:
            f_total = flat_input.get("follicles", flat_input.get("follicle_count"))
            try:
                val = float(f_total)
                mapped_record["Follicle No. (L)"] = val
                mapped_record["Follicle No. (R)"] = val
            except Exception:
                pass

        # Calculate BMI if height and weight provided but BMI missing
        if "bmi" not in flat_input:
            w = flat_input.get("weight") or flat_input.get("weight_kg")
            h = flat_input.get("height") or flat_input.get("height_cm")
            if w and h:
                try:
                    h_m = float(h) / 100.0 if float(h) > 3.0 else float(h)
                    mapped_record["BMI"] = float(w) / (h_m * h_m)
                except Exception:
                    pass

        # 2. Iterate each standard training feature
        for target_col in self.feature_cols:
            if target_col in mapped_record:
                continue

            # Check direct match
            if target_col in raw_input:
                mapped_record[target_col] = raw_input[target_col]
                continue
            if target_col.lower() in flat_input:
                mapped_record[target_col] = flat_input[target_col.lower()]
                continue

            # Check known aliases
            aliases = FEATURE_ALIASES.get(target_col, [])
            matched = False
            for alias in aliases:
                a_lower = alias.lower()
                if a_lower in flat_input:
                    val = flat_input[a_lower]
                    # Format conversions
                    if target_col == "Cycle(R/I)":
                        # Irregular is 2, Regular is 4 or 1 in dataset
                        if isinstance(val, bool):
                            val = 2 if val else 4
                        elif str(val).lower() in ("i", "irregular", "true", "yes", "2"):
                            val = 2
                        elif str(val).lower() in ("r", "regular", "false", "no", "4", "1"):
                            val = 4
                    elif target_col.endswith("(Y/N)"):
                        if isinstance(val, bool):
                            val = 1 if val else 0
                        elif str(val).lower() in ("yes", "y", "true", "1"):
                            val = 1
                        elif str(val).lower() in ("no", "n", "false", "0"):
                            val = 0

                    mapped_record[target_col] = val
                    matched = True
                    break

            if not matched:
                mapped_record[target_col] = np.nan

        # 3. Derive interaction features if components are available
        f_l = mapped_record.get("Follicle No. (L)")
        f_r = mapped_record.get("Follicle No. (R)")
        if pd.notna(f_l) or pd.notna(f_r):
            mapped_record["follicle_sum"] = (0.0 if pd.isna(f_l) else float(f_l)) + (0.0 if pd.isna(f_r) else float(f_r))

        lh = mapped_record.get("LH(mIU/mL)")
        fsh = mapped_record.get("FSH(mIU/mL)")
        if pd.notna(lh) and pd.notna(fsh) and float(fsh) > 0.05:
            mapped_record["lh_fsh_ratio"] = float(lh) / float(fsh)

        waist = mapped_record.get("Waist(inch)")
        hip = mapped_record.get("Hip(inch)")
        if pd.notna(waist) and pd.notna(hip) and float(hip) > 1.0:
            mapped_record["waist_hip_ratio_derived"] = float(waist) / float(hip)

        sbp = mapped_record.get("BP _Systolic (mmHg)")
        dbp = mapped_record.get("BP _Diastolic (mmHg)")
        if pd.notna(sbp) and pd.notna(dbp):
            mapped_record["mean_arterial_pressure"] = float(dbp) + (float(sbp) - float(dbp)) / 3.0
            mapped_record["pulse_pressure"] = float(sbp) - float(dbp)

        pulse = mapped_record.get("Pulse rate(bpm)")
        hrv = mapped_record.get("hrv_rmssd_ms")
        if pd.notna(pulse) and pd.notna(hrv) and float(hrv) > 1.0:
            mapped_record["autonomic_sympathetic_ratio"] = float(pulse) / float(hrv)

        bmi = mapped_record.get("BMI")
        if pd.notna(bmi):
            mapped_record["bmi_derived"] = float(bmi)

        return pd.DataFrame([mapped_record], columns=self.feature_cols)

    def predict(
        self,
        subject: Dict[str, Any],
        ground_truth: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Perform comprehensive PCOS and Complication detection on a test subject."""
        start_t = time.perf_counter()
        row_df = self.normalize_input(subject)

        # 1. Primary Condition Detection (PCOS/PCOD)
        pcos_pred = int(self.detection_pipeline.predict(row_df)[0])
        try:
            pcos_proba = float(self.detection_pipeline.predict_proba(row_df)[0, 1])
        except Exception:
            pcos_proba = float(pcos_pred)

        has_pcod = (pcos_pred == 1)

        # Confidence level
        confidence_pct = pcos_proba * 100.0 if has_pcod else (1.0 - pcos_proba) * 100.0

        if pcos_proba >= 0.80:
            risk_tier = "HIGH"
        elif pcos_proba >= 0.50:
            risk_tier = "MODERATE"
        elif pcos_proba >= 0.25:
            risk_tier = "MILD / BORDERLINE"
        else:
            risk_tier = "LOW / NORMAL"

        # 2. Complication Detection Models
        complications: Dict[str, Any] = {}
        comp_summary_flags: List[str] = []

        domain_names = {
            "glycemic_complication": "Glycemic & Insulin Resistance Risk",
            "cardiovascular_complication": "Cardiovascular & Hypertension Risk",
            "metabolic_complication": "Metabolic Adiposity & Weight Dysregulation Risk",
            "cycle_complication": "Endometrial & Menstrual Dysfunction Risk",
            "autonomic_complication": "Autonomic & Sympathetic Strain Risk",
        }

        domain_descriptions = {
            "glycemic_complication": "Impaired fasting glucose regulation or insulin resistance indicators.",
            "cardiovascular_complication": "Resting tachycardia or elevated blood pressure strain.",
            "metabolic_complication": "Clinical central adiposity, elevated BMI (>= 25 kg/m²), or weight gain.",
            "cycle_complication": "Prolonged oligomenorrhea / amenorrhea with hyperandrogenic endometrial exposure.",
            "autonomic_complication": "Sympathovagal imbalance, elevated stress index, or suppressed HRV recovery.",
        }

        for cid, pipe in self.complication_pipelines.items():
            c_pred = int(pipe.predict(row_df)[0])
            try:
                c_proba = float(pipe.predict_proba(row_df)[0, 1])
            except Exception:
                c_proba = float(c_pred)

            has_risk = (c_pred == 1)
            name = domain_names.get(cid, cid)
            desc = domain_descriptions.get(cid, "")

            if c_proba >= 0.80:
                c_tier = "HIGH"
            elif c_proba >= 0.50:
                c_tier = "MODERATE"
            else:
                c_tier = "LOW"

            if has_risk:
                comp_summary_flags.append(name)

            complications[cid] = {
                "name": name,
                "detected": has_risk,
                "probability_pct": round(c_proba * 100.0, 1),
                "risk_score_pct": round(c_proba * 100.0, 1),
                "severity_tier": c_tier,
                "description": desc,
            }

        # 3. Rotterdam 2023 Guideline Criteria Cross-Evaluation
        rotterdam = self._evaluate_rotterdam_criteria(subject, row_df)

        # 4. Synthesize Clinical Recommendations
        recommendations = self._generate_recommendations(has_pcod, complications, rotterdam)

        # 5. Check Ground Truth Concordance if provided
        concordance = None
        if ground_truth:
            gt_has_pcod = ground_truth.get("has_pcod", ground_truth.get("pcos_detected"))
            is_det_correct = (has_pcod == bool(gt_has_pcod)) if gt_has_pcod is not None else None
            concordance = {
                "detection_matches_ground_truth": is_det_correct,
                "ground_truth_label": "Positive" if gt_has_pcod else "Negative",
            }

        # 5. Explainable AI (XAI) Feature Attribution
        xai_data = None
        try:
            from src.disease_modules.xai_explainer import XAIExplainer
            explainer = XAIExplainer(self)
            xai_res = explainer.explain(subject, pcos_proba=pcos_proba)
            xai_data = xai_res.to_dict()
        except Exception:
            pass

        inference_time_ms = (time.perf_counter() - start_t) * 1000.0

        return {
            "subject_summary": {
                "age": subject.get("age", subject.get("age_years", "N/A")),
                "bmi": round(float(subject.get("bmi")), 1) if subject.get("bmi") else "N/A",
                "cycle_length": subject.get("cycle_length", "N/A"),
                "glucose": subject.get("glucose", subject.get("fasting_glucose", "N/A")),
            },
            "pcos_detection": {
                "has_pcod": has_pcod,
                "status_label": "POSITIVE (PCOD / PCOS Detected)" if has_pcod else "NEGATIVE (Normal Physiological Pattern)",
                "probability_pct": round(pcos_proba * 100.0, 1),
                "confidence_pct": round(confidence_pct, 1),
                "risk_tier": risk_tier,
                "model_verdict": "CONDITION DETECTED" if has_pcod else "NO CONDITION DETECTED",
                "inference_time_ms": round(inference_time_ms, 2),
            },
            "complication_detection": {
                "domains": complications,
                "detected_complications_count": len(comp_summary_flags),
                "detected_complications_list": comp_summary_flags,
                "overall_complication_burden": (
                    "HIGH BURDEN (3+ domains flagged)"
                    if len(comp_summary_flags) >= 3
                    else ("MODERATE BURDEN (1-2 domains flagged)" if len(comp_summary_flags) > 0 else "LOW / NO CURRENT COMPLICATIONS")
                ),
            },
            "rotterdam_guideline_evaluation": rotterdam,
            "xai_attribution": xai_data,
            "clinical_recommendations": recommendations,
            "ground_truth_concordance": concordance,
            "disclaimer": (
                "ENDO-TWIN NEXUS AI is an investigational risk screening and physiological modeling system "
                "conforming to the 2003 Rotterdam Consensus & 2023 International Guidelines. Final medical diagnosis "
                "and therapeutic management must be established by a qualified healthcare professional."
            ),
        }

    def _evaluate_rotterdam_criteria(self, subject: Dict[str, Any], row_df: pd.DataFrame) -> Dict[str, Any]:
        """Verify Rotterdam consensus criteria (requires >= 2 of 3 features)."""
        # Criterion 1: Ovulatory Dysfunction (OD)
        cycle_irr = subject.get("cycle_irregular")
        if cycle_irr is None and "menstrual_irregularity" in subject:
            cycle_irr = bool(subject.get("menstrual_irregularity"))
        if cycle_irr is None and row_df is not None and "Cycle(R/I)" in row_df.columns:
            try:
                cycle_irr = (float(row_df["Cycle(R/I)"].iloc[0]) == 2.0)
            except Exception:
                pass

        cycle_len = subject.get("cycle_length", subject.get("cycle_length_days", subject.get("usual_cycle_length_days")))
        if cycle_len is None and row_df is not None and "Cycle length(days)" in row_df.columns:
            try:
                cycle_len = float(row_df["Cycle length(days)"].iloc[0])
            except Exception:
                pass

        od_met = False
        od_evidence = []
        if cycle_irr is True:
            od_met = True
            od_evidence.append("Irregular / unpredictable menstrual cycles")
        if cycle_len:
            try:
                cl = float(cycle_len)
                if cl > 35:
                    od_met = True
                    od_evidence.append(f"Oligomenorrhea (cycle length {cl:.0f} days > 35 days)")
                elif 15 <= cl < 21:
                    od_met = True
                    od_evidence.append(f"Polymenorrhea (cycle length {cl:.0f} days < 21 days)")
                elif cl < 15 and cycle_irr is True:
                    od_met = True
                    od_evidence.append(f"Markedly shortened menstrual cycle pattern ({cl:.0f} days < 15 days)")
            except Exception:
                pass

        # Criterion 2: Hyperandrogenism (HA)
        ha_met = False
        ha_evidence = []
        if subject.get("hirsutism") or subject.get("hirsutism_present") or subject.get("hair_growth"):
            ha_met = True
            ha_evidence.append("Clinical hirsutism (excessive terminal hair growth)")
        elif row_df is not None and "hair growth(Y/N)" in row_df.columns:
            try:
                if float(row_df["hair growth(Y/N)"].iloc[0]) == 1.0:
                    ha_met = True
                    ha_evidence.append("Clinical hirsutism (excessive hair growth noted)")
            except Exception:
                pass

        if subject.get("acne") or subject.get("acne_present") or subject.get("pimples"):
            ha_met = True
            ha_evidence.append("Persistent / treatment-resistant acne")
        elif row_df is not None and "Pimples(Y/N)" in row_df.columns:
            try:
                if float(row_df["Pimples(Y/N)"].iloc[0]) == 1.0:
                    ha_met = True
                    ha_evidence.append("Persistent acne vulgaris noted")
            except Exception:
                pass

        if subject.get("alopecia") or subject.get("hair_loss"):
            ha_met = True
            ha_evidence.append("Female-pattern androgenic alopecia")

        tot_test = subject.get("total_testosterone", subject.get("total_testosterone_ng_dl", subject.get("testosterone")))
        if tot_test is not None:
            try:
                tt = float(tot_test)
                if tt >= 55.0:
                    ha_met = True
                    ha_evidence.append(f"Biochemical hyperandrogenemia (Total Testosterone {tt:.1f} ng/dL >= 55 ng/dL)")
            except Exception:
                pass

        free_test = subject.get("free_testosterone", subject.get("free_testosterone_pg_ml"))
        if free_test is not None:
            try:
                ft = float(free_test)
                if ft >= 4.5:
                    ha_met = True
                    ha_evidence.append(f"Elevated Free Testosterone ({ft:.1f} pg/mL >= 4.5 pg/mL)")
            except Exception:
                pass

        dheas = subject.get("dheas", subject.get("dhea_s", subject.get("dheas_ug_dl")))
        if dheas is not None:
            try:
                dh = float(dheas)
                if dh >= 350.0:
                    ha_met = True
                    ha_evidence.append(f"Elevated Adrenal Androgen DHEA-S ({dh:.0f} µg/dL >= 350 µg/dL)")
            except Exception:
                pass

        lh = subject.get("lh", subject.get("lh_miu_ml"))
        fsh = subject.get("fsh", subject.get("fsh_miu_ml"))
        if lh and fsh:
            try:
                if float(lh) / max(0.1, float(fsh)) >= 2.0:
                    ha_met = True
                    ha_evidence.append(f"Biochemical androgenic/neuroendocrine shift (LH:FSH = {float(lh)/float(fsh):.1f}:1)")
            except Exception:
                pass

        # Criterion 3: Polycystic Ovarian Morphology (PCOM)
        pcom_met = False
        pcom_evidence = []
        fl = subject.get("follicles_l", subject.get("follicles_left", 0))
        fr = subject.get("follicles_r", subject.get("follicles_right", 0))
        f_count = subject.get("follicle_count", subject.get("ultrasound_follicle_count", 0))
        try:
            max_f = max(float(fl or 0), float(fr or 0), float(f_count or 0))
            if max_f >= 12:
                pcom_met = True
                pcom_evidence.append(f"Ultrasonographic follicle density: {max_f:.0f} follicles in single ovary (>= 12-20 threshold)")
        except Exception:
            pass

        if not pcom_met and row_df is not None:
            try:
                if "follicle_sum" in row_df.columns and float(row_df["follicle_sum"].iloc[0]) >= 20:
                    pcom_met = True
                    pcom_evidence.append(f"Ultrasonographic follicle density: {float(row_df['follicle_sum'].iloc[0]):.0f} total bilateral follicles (>= 20 threshold)")
                elif "Follicle No. (L)" in row_df.columns and float(row_df["Follicle No. (L)"].iloc[0]) >= 12:
                    pcom_met = True
                    pcom_evidence.append(f"Ultrasonographic follicle density: {float(row_df['Follicle No. (L)'].iloc[0]):.0f} follicles in left ovary (>= 12 threshold)")
                elif "Follicle No. (R)" in row_df.columns and float(row_df["Follicle No. (R)"].iloc[0]) >= 12:
                    pcom_met = True
                    pcom_evidence.append(f"Ultrasonographic follicle density: {float(row_df['Follicle No. (R)'].iloc[0]):.0f} follicles in right ovary (>= 12 threshold)")
            except Exception:
                pass

        ov_vol = subject.get("ovarian_volume")
        if ov_vol:
            try:
                import re
                m = re.search(r"(\d+(\.\d+)?)", str(ov_vol))
                if m and float(m.group(1)) >= 10.0:
                    pcom_met = True
                    pcom_evidence.append(f"Ovarian volume {float(m.group(1)):.1f} cm³ >= 10.0 cm³ threshold for PCOM")
            except Exception:
                pass

        amh = subject.get("amh", subject.get("amh_ng_ml"))
        if amh:
            try:
                if float(amh) >= 5.0:
                    pcom_met = True
                    pcom_evidence.append(f"Elevated Anti-Müllerian Hormone (AMH {float(amh):.1f} ng/mL >= 5.0 ng/mL proxy for PCOM)")
            except Exception:
                pass

        criteria_count = int(od_met) + int(ha_met) + int(pcom_met)
        guideline_confirmed = (criteria_count >= 2)

        # Phenotype Mapping
        if od_met and ha_met and pcom_met:
            phenotype = "Phenotype A (Classic / Full)"
            desc = "Features all three cardinal criteria: Ovulatory Dysfunction, Hyperandrogenism, and Polycystic Ovarian Morphology. Carries the highest metabolic and cardiometabolic complication risk."
        elif od_met and ha_met and not pcom_met:
            phenotype = "Phenotype B (Classic Non-PCOM)"
            desc = "Ovulatory dysfunction and hyperandrogenism with normal ovarian morphology. High risk of insulin resistance and metabolic dysfunction."
        elif not od_met and ha_met and pcom_met:
            phenotype = "Phenotype C (Ovulatory PCOS)"
            desc = "Hyperandrogenism and polycystic ovarian morphology with preserved regular menses. Milder metabolic risk profile."
        elif od_met and not ha_met and pcom_met:
            phenotype = "Phenotype D (Non-Hyperandrogenic)"
            desc = "Ovulatory dysfunction and polycystic morphology without clinical or biochemical androgen excess. Often linked to hypothalamic or post-pill adjustments."
        elif criteria_count == 1:
            phenotype = "Incomplete / Subclinical Criteria (1/3 Features Met)"
            desc = "1 cardinal Rotterdam feature detected. Findings represent subclinical endocrine or ovarian morphological activity requiring longitudinal monitoring."
        else:
            phenotype = "Normal Physiological Homeostasis"
            desc = "0/3 Rotterdam criteria met. Findings are consistent with normal physiological homeostasis."

        return {
            "rotterdam_criteria_met_count": f"{criteria_count}/3",
            "clinical_summary": f"{criteria_count}/3 Rotterdam Criteria Met",
            "guideline_confirmed_pcos": guideline_confirmed,
            "phenotype": phenotype,
            "phenotype_description": desc,
            "criteria_breakdown": {
                "ovulatory_dysfunction": {"met": od_met, "evidence": od_evidence or ["Normal cycle frequency & regularity"]},
                "hyperandrogenism": {"met": ha_met, "evidence": ha_evidence or ["No overt clinical or biochemical androgen excess"]},
                "polycystic_ovary_morphology": {"met": pcom_met, "evidence": pcom_evidence or ["Normal follicle count and normal AMH"]},
            },
        }

    def _generate_recommendations(
        self,
        has_pcod: bool,
        complications: Dict[str, Any],
        rotterdam: Dict[str, Any],
    ) -> List[str]:
        recs = []
        if not has_pcod:
            recs.append("Maintain consistent sleep architecture and regular physical activity to sustain healthy hormonal homeostasis.")
            recs.append("Continue periodic baseline tracking using the ENDO-TWIN wearable sensor to monitor longitudinal stability.")
            return recs

        # Specific recommendations based on detected risks
        if complications.get("glycemic_complication", {}).get("detected"):
            recs.append("Consider an oral glucose tolerance test (75g OGTT) with fasting insulin to assess insulin sensitivity and HOMA-IR.")
            recs.append("Implement a low-glycemic, anti-inflammatory dietary pattern (Mediterranean or high-fiber low-GI).")

        if complications.get("cycle_complication", {}).get("detected"):
            recs.append("For cycles longer than 90 days, clinical evaluation is advised to safeguard endometrial health.")
            recs.append("Supplementation with Myo-Inositol + D-Chiro-Inositol (40:1 ratio) has clinical evidence supporting ovulatory resumption.")

        if complications.get("cardiovascular_complication", {}).get("detected"):
            recs.append("Schedule periodic blood pressure screening and a comprehensive lipid profile (ApoB, Triglyceride/HDL ratio).")

        if complications.get("autonomic_complication", {}).get("detected"):
            recs.append("Incorporate daily autonomic recovery practices (diaphragmatic breathing, sleep hygiene, parasympathetic rest).")

        recs.append("Consult an endocrinologist or reproductive specialist with the exported ENDO-TWIN digital report for comprehensive clinical care.")
        return recs


def print_formatted_result(result: Dict[str, Any]):
    """Print high-fidelity clinical diagnostic evaluation to terminal."""
    pcos = result["pcos_detection"]
    comp = result["complication_detection"]
    rot = result["rotterdam_guideline_evaluation"]
    subj = result["subject_summary"]

    print("\n" + "=" * 80)
    print("               ENDO-TWIN NEXUS — AI DIAGNOSTIC REPORT               ")
    print("=" * 80)

    print(f"\n[SUBJECT SUMMARY] Age: {subj['age']} yrs | BMI: {subj['bmi']} kg/m² | Cycle: {subj['cycle_length']} days | Glucose: {subj['glucose']} mg/dL")

    # 1. Condition Detection Header
    print("\n" + "─" * 80)
    if pcos["has_pcod"]:
        print(f" ► CONDITION DETECTION:   \033[1;31m{pcos['status_label']}\033[0m")
    else:
        print(f" ► CONDITION DETECTION:   \033[1;32m{pcos['status_label']}\033[0m")
    print(f"   Probability:           {pcos['probability_pct']}%  (Confidence: {pcos['confidence_pct']}%)")
    print(f"   Risk Tier:             {pcos['risk_tier']}")
    print(f"   Ensemble Verdict:      {pcos['model_verdict']}")

    # 2. Rotterdam Consensus
    print("\n" + "─" * 80)
    print(f" ► ROTTERDAM GUIDELINE:   {rot['phenotype']}")
    print(f"   Criteria Met:          {rot['rotterdam_criteria_met_count']} (>= 2 required for clinical diagnosis)")
    print(f"   Phenotype Details:     {rot['phenotype_description']}")
    for crit_name, crit_data in rot["criteria_breakdown"].items():
        status = "[✓] MET" if crit_data["met"] else "[✗] NOT MET"
        ev = "; ".join(crit_data["evidence"])
        print(f"     • {crit_name.replace('_', ' ').title():<26} {status:<10} ({ev})")

    # 3. Complication Detection
    print("\n" + "─" * 80)
    print(f" ► COMPLICATION DETECTION: {comp['overall_complication_burden']}")
    for cid, c_data in comp["domains"].items():
        flag = "\033[1;33m[!] DETECTED\033[0m" if c_data["detected"] else "\033[1;32m[✓] NORMAL\033[0m"
        print(f"   • {c_data['name']:<42} {flag:<15} ({c_data['probability_pct']}% prob | {c_data['severity_tier']})")
        print(f"     Context: {c_data['description']}")

    # 4. Explainable AI (XAI) Feature Attribution
    if result.get("xai_attribution"):
        xai = result["xai_attribution"]
        print("\n" + "─" * 80)
        print(" ► EXPLAINABLE AI (XAI) BIOMARKER ATTRIBUTION:")
        if xai.get("waterfall_ascii_chart"):
            print(xai["waterfall_ascii_chart"])
        if xai.get("narrative_explanation"):
            print(f"\n   Clinical Rationale: {xai['narrative_explanation']}")

    # 4. Ground Truth Concordance (if available)
    if result.get("ground_truth_concordance"):
        gt = result["ground_truth_concordance"]
        match_str = "\033[1;32mCONCORDANT (100% Correct)\033[0m" if gt["detection_matches_ground_truth"] else "\033[1;31mDISCORDANT\033[0m"
        print("\n" + "─" * 80)
        print(f" ► VALIDATION AUDIT:      Ground Truth = {gt['ground_truth_label']} | Result = {match_str}")

    # 5. Recommendations
    print("\n" + "─" * 80)
    print(" ► CLINICAL & LIFESTYLE GUIDANCE:")
    for i, r in enumerate(result["clinical_recommendations"], 1):
        print(f"   {i}. {r}")

    print("\n" + "=" * 80 + "\n")


def run_benchmark_cases():
    """Run evaluation across all standardized test subjects."""
    print("\n================================================================================")
    print("      RUNNING BENCHMARK TEST CASES ON TRAINED ENSEMBLE MODEL                    ")
    print("================================================================================")
    predictor = PCOSAIPredictor()

    total_cases = len(BENCHMARK_SUBJECTS)
    correct_cases = 0

    for case_id, case_info in BENCHMARK_SUBJECTS.items():
        print(f"\n>>> EVALUATING TEST SUBJECT: {case_id}")
        print(f"    Scenario: {case_info['description']}")

        res = predictor.predict(case_info["data"], ground_truth=case_info["expected"])
        print_formatted_result(res)

        gt = res.get("ground_truth_concordance", {})
        if gt.get("detection_matches_ground_truth") is True:
            correct_cases += 1

    print("=" * 80)
    print(f" BENCHMARK RESULTS: {correct_cases}/{total_cases} CASES PERFECTLY CONCORDANT ({(correct_cases/total_cases)*100:.1f}%)")
    print("=" * 80 + "\n")


def run_interactive():
    """Prompt user for test subject values in terminal."""
    print("\n" + "=" * 60)
    print("      ENDO-TWIN NEXUS — INTERACTIVE TEST SUBJECT EVALUATOR      ")
    print("=" * 60)
    predictor = PCOSAIPredictor()

    def get_num(prompt: str, default: float) -> float:
        val = input(f"{prompt} [default: {default}]: ").strip()
        if not val:
            return default
        try:
            return float(val)
        except ValueError:
            return default

    def get_bool(prompt: str, default: bool) -> bool:
        val = input(f"{prompt} (y/n) [default: {'y' if default else 'n'}]: ").strip().lower()
        if not val:
            return default
        return val in ("y", "yes", "true", "1")

    subj: Dict[str, Any] = {}
    subj["age"] = get_num("Age (years)", 24.0)
    subj["weight"] = get_num("Weight (kg)", 65.0)
    subj["height"] = get_num("Height (cm)", 162.0)
    subj["cycle_irregular"] = get_bool("Are menstrual cycles irregular / variable?", True)
    subj["cycle_length"] = get_num("Typical cycle length in days", 42.0)
    subj["hirsutism"] = get_bool("Any clinical hirsutism (excess facial/body hair)?", True)
    subj["acne"] = get_bool("Persistent acne / pimples?", True)
    subj["skin_darkening"] = get_bool("Skin darkening / Acanthosis nigricans?", False)
    subj["weight_gain"] = get_bool("Unexplained or rapid weight gain?", True)
    subj["glucose"] = get_num("Fasting blood glucose (mg/dL)", 105.0)
    subj["follicles"] = get_num("Ultrasound follicle count per ovary (or 0 if not scanned)", 14.0)
    subj["pulse"] = get_num("Resting heart rate / pulse (bpm)", 78.0)
    subj["sbp"] = get_num("Systolic Blood Pressure (mmHg)", 122.0)
    subj["dbp"] = get_num("Diastolic Blood Pressure (mmHg)", 80.0)

    result = predictor.predict(subj)
    print_formatted_result(result)


def main():
    parser = argparse.ArgumentParser(description="ENDO-TWIN NEXUS — PCOS & Complication AI Inference")
    parser.add_argument("--benchmark", action="store_true", help="Run standard benchmark test subjects")
    parser.add_argument("--interactive", action="store_true", help="Interactively enter test subject parameters")
    parser.add_argument("--subject", type=str, help="JSON string representing test subject features")
    parser.add_argument("--file", type=str, help="Path to JSON file with test subject features")

    args = parser.parse_args()

    if args.benchmark:
        run_benchmark_cases()
    elif args.interactive:
        run_interactive()
    elif args.subject:
        predictor = PCOSAIPredictor()
        data = json.loads(args.subject)
        result = predictor.predict(data)
        print_formatted_result(result)
    elif args.file:
        predictor = PCOSAIPredictor()
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)
        result = predictor.predict(data)
        print_formatted_result(result)
    else:
        # Default: run benchmarks
        run_benchmark_cases()


if __name__ == "__main__":
    main()
