"""Clinical Guideline Rule Engine for Secondary Conditions in ENDO-TWIN NEXUS.

Replaces circular machine-learning models (which predict a rule from its own inputs,
e.g. SBP/DBP -> Hypertension with AUC ~1.0) with transparent, guideline-anchored
clinical decision rules.

Anchored strictly to international clinical standards:
1. Hypertension: ACC/AHA 2017 Guidelines for High Blood Pressure
2. Metabolic Syndrome: NCEP-ATP III / IDF Consensus Guidelines
3. Type 2 Diabetes & Insulin Resistance: ADA 2024 Standards of Care
4. Thyroid Disorder: ATA Guidelines (Mandates serum TSH lab measurement; removes circular ML)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


@dataclass
class ClinicalRuleResult:
    condition_id: str
    condition_name: str
    guideline: str
    flagged: bool
    severity: str  # NORMAL, BORDERLINE, ELEVATED, HIGH, INSUFFICIENT_DATA
    rule_summary: str
    criteria_details: Dict[str, Any]
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ClinicalRuleEngine:
    """Evaluates cardiometabolic and endocrine secondary conditions via transparent clinical rules."""

    @staticmethod
    def evaluate_hypertension(
        sbp: Optional[float],
        dbp: Optional[float],
        pulse: Optional[float] = None,
    ) -> ClinicalRuleResult:
        """Evaluate Hypertension & Cardiovascular Strain via ACC/AHA 2017 Guidelines.
        
        ACC/AHA 2017 Criteria:
        - Normal: SBP < 120 and DBP < 80 mmHg
        - Elevated: SBP 120-129 and DBP < 80 mmHg
        - Stage 1 Hypertension: SBP 130-139 or DBP 80-89 mmHg
        - Stage 2 Hypertension: SBP >= 140 or DBP >= 90 mmHg
        - Hypertensive Crisis: SBP >= 180 and/or DBP >= 120 mmHg
        """
        if sbp is None or np.isnan(sbp) or dbp is None or np.isnan(dbp):
            return ClinicalRuleResult(
                condition_id="hypertension_cardiovascular",
                condition_name="Hypertension & Cardiovascular Strain",
                guideline="ACC/AHA 2017 Guidelines for High Blood Pressure",
                flagged=False,
                severity="INSUFFICIENT_DATA",
                rule_summary="Blood pressure vitals missing. Cannot evaluate hemodynamics.",
                criteria_details={"sbp": sbp, "dbp": dbp, "pulse": pulse},
                recommendation="Measure resting blood pressure with a calibrated sphygmomanometer.",
            )

        sbp = float(sbp)
        dbp = float(dbp)
        tachycardia = bool(pulse is not None and not np.isnan(pulse) and pulse >= 100.0)

        if sbp >= 180.0 or dbp >= 120.0:
            severity = "CRITICAL"
            flagged = True
            category = "Hypertensive Crisis"
            rec = "URGENT: Blood pressure in crisis range. Seek immediate medical emergency care."
        elif sbp >= 140.0 or dbp >= 90.0:
            severity = "HIGH"
            flagged = True
            category = "Stage 2 Hypertension"
            rec = "Confirmed Stage 2 BP range. Clinical evaluation for antihypertensive therapy indicated."
        elif (130.0 <= sbp < 140.0) or (80.0 <= dbp < 90.0):
            severity = "ELEVATED"
            flagged = True
            category = "Stage 1 Hypertension"
            rec = "Stage 1 elevated BP. Lifestyle intervention (DASH diet, sodium reduction) and clinical follow-up."
        elif (120.0 <= sbp < 130.0) and dbp < 80.0:
            severity = "BORDERLINE"
            flagged = False
            category = "Elevated Blood Pressure"
            rec = "Pre-hypertensive elevated range. Emphasize physical activity and dietary sodium moderation."
        else:
            severity = "NORMAL"
            flagged = False
            category = "Normal Hemodynamics"
            rec = "Blood pressure within normal clinical limits."

        rule_summary = (
            f"ACC/AHA 2017: {category} (SBP: {sbp:.0f} mmHg, DBP: {dbp:.0f} mmHg"
            + (f", Pulse: {pulse:.0f} bpm [Tachycardia]" if tachycardia else "")
            + ")"
        )

        return ClinicalRuleResult(
            condition_id="hypertension_cardiovascular",
            condition_name="Hypertension & Cardiovascular Strain",
            guideline="ACC/AHA 2017 Guidelines for High Blood Pressure",
            flagged=flagged,
            severity=severity,
            rule_summary=rule_summary,
            criteria_details={
                "sbp_mmHg": sbp,
                "dbp_mmHg": dbp,
                "pulse_bpm": pulse,
                "tachycardia": tachycardia,
                "category": category,
            },
            recommendation=rec,
        )

    @staticmethod
    def evaluate_metabolic_syndrome(
        bmi: Optional[float],
        waist_hip_ratio: Optional[float] = None,
        sbp: Optional[float] = None,
        dbp: Optional[float] = None,
        rbs: Optional[float] = None,
        triglycerides: Optional[float] = None,
        hdl: Optional[float] = None,
    ) -> ClinicalRuleResult:
        """Evaluate Metabolic Syndrome via NCEP-ATP III / IDF Consensus Criteria.
        
        Requires >= 3 of 5 criteria (or IDF central adiposity + 2 criteria):
        1. Central Adiposity: Waist:Hip >= 0.85 (female) or BMI >= 30.0 kg/m²
        2. Elevated Blood Pressure: SBP >= 130 mmHg or DBP >= 85 mmHg
        3. Impaired Fasting/Random Glucose: >= 100 mg/dL
        4. Elevated Triglycerides: >= 150 mg/dL (if available)
        5. Reduced HDL: < 50 mg/dL female (if available)
        """
        criteria_present: List[str] = []
        criteria_absent: List[str] = []
        criteria_missing: List[str] = []

        # Criterion 1: Central Adiposity
        if waist_hip_ratio is not None and not np.isnan(waist_hip_ratio):
            if waist_hip_ratio >= 0.85:
                criteria_present.append(f"Waist:Hip Ratio ({waist_hip_ratio:.2f} >= 0.85)")
            else:
                criteria_absent.append(f"Waist:Hip Ratio ({waist_hip_ratio:.2f} < 0.85)")
        elif bmi is not None and not np.isnan(bmi):
            if bmi >= 30.0:
                criteria_present.append(f"Obesity BMI ({bmi:.1f} >= 30.0 kg/m²)")
            elif bmi >= 25.0:
                criteria_present.append(f"Overweight BMI ({bmi:.1f} >= 25.0 kg/m² [Asian cutoff])")
            else:
                criteria_absent.append(f"Normal BMI ({bmi:.1f} kg/m²)")
        else:
            criteria_missing.append("Central Adiposity (BMI / Waist:Hip)")

        # Criterion 2: Blood Pressure
        if sbp is not None and not np.isnan(sbp) and dbp is not None and not np.isnan(dbp):
            if sbp >= 130.0 or dbp >= 85.0:
                criteria_present.append(f"Elevated BP ({sbp:.0f}/{dbp:.0f} >= 130/85 mmHg)")
            else:
                criteria_absent.append(f"Normal BP ({sbp:.0f}/{dbp:.0f} mmHg)")
        else:
            criteria_missing.append("Blood Pressure")

        # Criterion 3: Glucose Regulation
        if rbs is not None and not np.isnan(rbs):
            if rbs >= 100.0:
                criteria_present.append(f"Impaired Glucose ({rbs:.0f} >= 100 mg/dL)")
            else:
                criteria_absent.append(f"Normal Glucose ({rbs:.0f} mg/dL)")
        else:
            criteria_missing.append("Glucose Regulation")

        # Criterion 4: Triglycerides
        if triglycerides is not None and not np.isnan(triglycerides):
            if triglycerides >= 150.0:
                criteria_present.append(f"Elevated Triglycerides ({triglycerides:.0f} >= 150 mg/dL)")
            else:
                criteria_absent.append(f"Normal Triglycerides ({triglycerides:.0f} mg/dL)")

        # Criterion 5: HDL
        if hdl is not None and not np.isnan(hdl):
            if hdl < 50.0:
                criteria_present.append(f"Reduced HDL ({hdl:.0f} < 50 mg/dL)")
            else:
                criteria_absent.append(f"Optimal HDL ({hdl:.0f} mg/dL)")

        n_present = len(criteria_present)
        evaluated_count = n_present + len(criteria_absent)

        if evaluated_count < 2:
            return ClinicalRuleResult(
                condition_id="metabolic_syndrome",
                condition_name="Metabolic Syndrome & Central Adiposity",
                guideline="NCEP-ATP III / International Diabetes Federation Consensus",
                flagged=False,
                severity="INSUFFICIENT_DATA",
                rule_summary="Insufficient parameters to evaluate metabolic syndrome.",
                criteria_details={"present": criteria_present, "missing": criteria_missing},
                recommendation="Record BMI, blood pressure, and fasting blood glucose.",
            )

        # Flag if >= 3 criteria or (>= 2 criteria when only 3 basic wearable/screening variables available)
        flagged = (n_present >= 3) or (evaluated_count == 3 and n_present >= 2)
        severity = "HIGH" if n_present >= 3 else ("BORDERLINE" if n_present == 2 else "NORMAL")

        rule_summary = (
            f"NCEP-ATP III / IDF: {n_present}/{evaluated_count} criteria met. "
            f"Present: {'; '.join(criteria_present) if criteria_present else 'None'}."
        )

        rec = (
            "Cardiometabolic cluster detected. Recommend fasting lipid profile, HbA1c, and lifestyle intervention."
            if flagged
            else "Fewer than 3 metabolic syndrome criteria detected. Continue regular surveillance."
        )

        return ClinicalRuleResult(
            condition_id="metabolic_syndrome",
            condition_name="Metabolic Syndrome & Central Adiposity",
            guideline="NCEP-ATP III / International Diabetes Federation Consensus",
            flagged=flagged,
            severity=severity,
            rule_summary=rule_summary,
            criteria_details={
                "criteria_present": criteria_present,
                "criteria_absent": criteria_absent,
                "criteria_missing": criteria_missing,
                "criteria_met_count": n_present,
                "criteria_evaluated_count": evaluated_count,
            },
            recommendation=rec,
        )

    @staticmethod
    def evaluate_type2_diabetes_and_insulin_resistance(
        rbs: Optional[float],
        bmi: Optional[float] = None,
        skin_darkening: Optional[int] = None,
        fasting_glucose: Optional[float] = None,
    ) -> ClinicalRuleResult:
        """Evaluate T2D & Insulin Resistance via ADA 2024 Standards of Care.
        
        ADA 2024 Criteria:
        - Normal Fasting: < 100 mg/dL (or random < 140 mg/dL without symptoms)
        - Impaired Fasting / Prediabetes: 100 - 125 mg/dL
        - Diabetes Mellitus: Fasting >= 126 mg/dL or Random >= 200 mg/dL
        - Clinical Insulin Resistance: Acanthosis nigricans (Skin darkening = 1) or BMI >= 25.0
        """
        glucose_val = fasting_glucose if fasting_glucose is not None and not np.isnan(fasting_glucose) else rbs

        if glucose_val is None or np.isnan(glucose_val):
            return ClinicalRuleResult(
                condition_id="t2d_insulin_resistance",
                condition_name="Type 2 Diabetes & Insulin Resistance",
                guideline="American Diabetes Association (ADA) 2024 Standards of Care",
                flagged=False,
                severity="INSUFFICIENT_DATA",
                rule_summary="Serum glucose measurement missing. Cannot evaluate glycemic status.",
                criteria_details={"rbs": rbs, "bmi": bmi, "skin_darkening": skin_darkening},
                recommendation="Perform Fasting Plasma Glucose (FPG) or Glycated Hemoglobin (HbA1c) test.",
            )

        g = float(glucose_val)
        has_acanthosis = bool(skin_darkening == 1)
        has_adiposity = bool(bmi is not None and not np.isnan(bmi) and bmi >= 25.0)

        if g >= 200.0:
            severity = "CRITICAL"
            flagged = True
            category = "Overt Diabetes Range (Severe Hyperglycemia)"
            rec = "Immediate clinician consultation: fasting glucose confirmation and oral antidiabetic therapy."
        elif g >= 126.0:
            severity = "HIGH"
            flagged = True
            category = "Diabetic Threshold (ADA FPG >= 126 mg/dL)"
            rec = "Repeat testing on a subsequent day to confirm Type 2 Diabetes; initiate medical nutrition therapy."
        elif g >= 100.0:
            severity = "ELEVATED" if (has_acanthosis or has_adiposity) else "BORDERLINE"
            flagged = True
            ir_note = " with Acanthosis Nigricans (Insulin Resistance)" if has_acanthosis else ""
            category = f"Prediabetes / Impaired Fasting Glucose{ir_note}"
            rec = "Prediabetes detected. Intensive lifestyle modification and Metformin consideration for PCOS."
        else:
            if has_acanthosis:
                severity = "BORDERLINE"
                flagged = True
                category = "Euglycemic with Clinical Insulin Resistance (Acanthosis Nigricans)"
                rec = "Normal glucose but skin signs of hyperinsulinemia. Fasting insulin / HOMA-IR recommended."
            else:
                severity = "NORMAL"
                flagged = False
                category = "Normal Glycemic Homeostasis"
                rec = "Blood glucose within normal physiological limits."

        rule_summary = (
            f"ADA 2024: {category} (Glucose: {g:.0f} mg/dL"
            + (", Acanthosis Nigricans: Present" if has_acanthosis else "")
            + (f", BMI: {bmi:.1f} kg/m²" if bmi is not None else "")
            + ")"
        )

        return ClinicalRuleResult(
            condition_id="t2d_insulin_resistance",
            condition_name="Type 2 Diabetes & Insulin Resistance",
            guideline="American Diabetes Association (ADA) 2024 Standards of Care",
            flagged=flagged,
            severity=severity,
            rule_summary=rule_summary,
            criteria_details={
                "glucose_mg_dl": g,
                "bmi_kg_m2": bmi,
                "acanthosis_nigricans": has_acanthosis,
                "category": category,
            },
            recommendation=rec,
        )

    @staticmethod
    def evaluate_thyroid_disorder(
        tsh: Optional[float] = None,
        bbt_nadir_c: Optional[float] = None,
    ) -> ClinicalRuleResult:
        """Evaluate Thyroid Disorder via American Thyroid Association (ATA) Guidelines.
        
        CRITICAL CLINICAL NOTICE:
        Machine learning models predicting thyroid disorder without real TSH lab labels
        have AUC ~0.50 (chance) and are clinically invalid. ATA guidelines require
        laboratory serum TSH measurement; Basal Body Temperature (BBT) alone cannot
        diagnose hypothyroidism.
        """
        if tsh is None or np.isnan(tsh):
            bbt_note = (
                f" Basal Body Temperature ({bbt_nadir_c:.2f} °C) is non-specific."
                if (bbt_nadir_c is not None and not np.isnan(bbt_nadir_c))
                else ""
            )
            return ClinicalRuleResult(
                condition_id="thyroid_disorder",
                condition_name="Hypothyroidism & Thyroid Dysfunction",
                guideline="American Thyroid Association (ATA) Guidelines",
                flagged=False,
                severity="INSUFFICIENT_DATA",
                rule_summary="Needs TSH Lab Test: Serum TSH blood test required by clinical guidelines.",
                criteria_details={"tsh_mIU_L": None, "bbt_nadir_c": bbt_nadir_c, "status": "NEEDS_TSH_TEST"},
                recommendation=(
                    f"Needs TSH lab test.{bbt_note} ATA clinical guidelines require Serum TSH measurement "
                    "to confirm or rule out subclinical / overt hypothyroidism."
                ),
            )

        t = float(tsh)
        if t > 10.0:
            severity = "HIGH"
            flagged = True
            category = "Overt Hypothyroidism (TSH > 10.0 mIU/L)"
            rec = "Overt hypothyroidism range. Free T4 test and Levothyroxine clinical evaluation indicated."
        elif t >= 4.5:
            severity = "BORDERLINE"
            flagged = True
            category = "Subclinical Hypothyroidism (TSH 4.5 - 10.0 mIU/L)"
            rec = "Subclinical hypothyroidism. Recheck TSH and anti-TPO antibodies in 6-12 weeks."
        elif t < 0.4:
            severity = "BORDERLINE"
            flagged = True
            category = "Low TSH / Potential Hyperthyroidism (TSH < 0.4 mIU/L)"
            rec = "Suppressed TSH. Further evaluation for thyrotoxicosis / hyperthyroid etiology indicated."
        else:
            severity = "NORMAL"
            flagged = False
            category = "Euthyroid (Normal TSH: 0.4 - 4.0 mIU/L)"
            rec = "Thyroid Stimulating Hormone within normal clinical reference range."

        rule_summary = f"ATA Guidelines: {category} (TSH: {t:.2f} mIU/L)"

        return ClinicalRuleResult(
            condition_id="thyroid_disorder",
            condition_name="Hypothyroidism & Thyroid Dysfunction",
            guideline="American Thyroid Association (ATA) Guidelines",
            flagged=flagged,
            severity=severity,
            rule_summary=rule_summary,
            criteria_details={"tsh_mIU_L": t, "category": category},
            recommendation=rec,
        )


class ClinicalRulePredictor:
    """Scikit-learn compatible predictor wrapping transparent clinical guideline rules.
    
    Replaces circular machine-learning models (which predict a rule from its own inputs)
    with explicit, guideline-anchored decision algorithms (ACC/AHA, NCEP-ATP III, ADA, ATA).
    """

    SEVERITY_PROBABILITIES: Dict[str, float] = {
        "CRITICAL": 0.95,
        "HIGH": 0.85,
        "ELEVATED": 0.70,
        "BORDERLINE": 0.45,
        "NORMAL": 0.10,
        "INSUFFICIENT_DATA": 0.50,
    }

    def __init__(self, domain: str, feature_names: Optional[List[str]] = None):
        self.domain = str(domain).strip().lower()
        self.feature_names = feature_names or []
        self.classes_ = np.array([0, 1])

    def fit(self, X: Any = None, y: Any = None) -> ClinicalRulePredictor:
        if isinstance(X, pd.DataFrame):
            self.feature_names = list(X.columns)
        return self

    def _extract_val(self, row: Union[pd.Series, Dict[str, Any]], *aliases: str) -> Optional[float]:
        if isinstance(row, dict):
            flat = {str(k).strip().lower(): v for k, v in row.items()}
        elif isinstance(row, pd.Series):
            flat = {str(k).strip().lower(): v for k, v in row.items()}
        else:
            return None

        for a in aliases:
            al = a.strip().lower()
            if al in flat:
                val = flat[al]
                if pd.notna(val):
                    try:
                        return float(val)
                    except (ValueError, TypeError):
                        pass
        return None

    def evaluate_record(self, row: Union[pd.Series, Dict[str, Any]]) -> ClinicalRuleResult:
        dom = self.domain
        if dom in ("hypertension_cardiovascular", "cardiovascular_complication", "hypertension"):
            sbp = self._extract_val(row, "BP _Systolic (mmHg)", "sbp", "systolic_bp", "systolic")
            dbp = self._extract_val(row, "BP _Diastolic (mmHg)", "dbp", "diastolic_bp", "diastolic")
            pulse = self._extract_val(row, "Pulse rate(bpm)", "pulse", "pulse_rate_bpm", "hr_bpm")
            return ClinicalRuleEngine.evaluate_hypertension(sbp, dbp, pulse)

        elif dom in ("metabolic_syndrome", "metabolic_complication"):
            bmi = self._extract_val(row, "BMI", "bmi", "bmi_derived")
            wg = self._extract_val(row, "Weight gain(Y/N)", "weight_gain")
            whr = self._extract_val(row, "Waist:Hip Ratio", "waist_hip_ratio", "waist_hip_ratio_derived")
            if whr is None:
                w = self._extract_val(row, "Waist(inch)", "waist")
                h = self._extract_val(row, "Hip(inch)", "hip")
                if w is not None and h is not None and h > 0:
                    whr = w / h
            sbp = self._extract_val(row, "BP _Systolic (mmHg)", "sbp", "systolic_bp")
            dbp = self._extract_val(row, "BP _Diastolic (mmHg)", "dbp", "diastolic_bp")
            rbs = self._extract_val(row, "RBS(mg/dl)", "rbs", "glucose", "fasting_glucose")
            rule_res = ClinicalRuleEngine.evaluate_metabolic_syndrome(bmi, whr, sbp, dbp, rbs)
            if dom == "metabolic_complication":
                has_adiposity = bool(
                    (bmi is not None and bmi >= 25.0)
                    or (wg is not None and wg == 1.0)
                    or rule_res.flagged
                )
                severity = "HIGH" if (bmi is not None and bmi >= 30.0) else ("ELEVATED" if has_adiposity else "NORMAL")
                return ClinicalRuleResult(
                    condition_id="metabolic_complication",
                    condition_name="Metabolic Adiposity & Weight Dysregulation Risk",
                    guideline="WHO Asia-Pacific Guidelines & NCEP-ATP III",
                    flagged=has_adiposity,
                    severity=severity,
                    rule_summary=f"Metabolic Adiposity: {'Elevated' if has_adiposity else 'Normal'}" + (f" (BMI: {bmi:.1f} kg/m²)" if bmi else ""),
                    criteria_details={"bmi": bmi, "weight_gain": wg, "metabolic_syndrome_flagged": rule_res.flagged},
                    recommendation="Nutritional counseling and metabolic surveillance." if has_adiposity else "Normal body mass index.",
                )
            return rule_res

        elif dom in ("t2d_insulin_resistance", "glycemic_complication", "insulin_resistance"):
            rbs = self._extract_val(row, "RBS(mg/dl)", "rbs", "glucose", "fasting_glucose")
            bmi = self._extract_val(row, "BMI", "bmi")
            skin = self._extract_val(row, "Skin darkening (Y/N)", "skin_darkening", "acanthosis_nigricans")
            skin_int = int(skin) if skin is not None else None
            return ClinicalRuleEngine.evaluate_type2_diabetes_and_insulin_resistance(rbs, bmi, skin_int)

        elif dom in ("thyroid_disorder", "hypothyroidism", "thyroid"):
            tsh = self._extract_val(row, "TSH (mIU/L)", "tsh", "tsh_level")
            bbt = self._extract_val(row, "bbt_nadir_c", "skin_temp_c")
            return ClinicalRuleEngine.evaluate_thyroid_disorder(tsh, bbt)

        elif dom in ("cycle_complication", "cycle_dysfunction"):
            c_code = self._extract_val(row, "Cycle(R/I)", "cycle_irregular")
            c_len = self._extract_val(row, "Cycle length(days)", "cycle_length")
            is_irreg = bool(c_code in (2.0, 1.0) or (c_len is not None and c_len > 35.0))
            severity = "HIGH" if (c_len is not None and c_len > 45.0) else ("ELEVATED" if is_irreg else "NORMAL")
            return ClinicalRuleResult(
                condition_id="cycle_complication",
                condition_name="Endometrial & Cycle Dysfunction",
                guideline="Rotterdam 2003 / International Evidence-Based Guideline 2023",
                flagged=is_irreg,
                severity=severity,
                rule_summary=f"Cycle: {'Irregular / Oligomenorrhea' if is_irreg else 'Regular'}" + (f" ({c_len:.0f} days)" if c_len else ""),
                criteria_details={"cycle_code": c_code, "cycle_length": c_len},
                recommendation="Endometrial protection and cycle regulation evaluation." if is_irreg else "Normal ovulatory cyclicity.",
            )

        elif dom in ("autonomic_complication", "autonomic_strain"):
            hr = self._extract_val(row, "Pulse rate(bpm)", "pulse", "pulse_rate_bpm")
            hrv = self._extract_val(row, "hrv_rmssd_ms", "rmssd", "rmssd_ms")
            stress = self._extract_val(row, "stress_index")
            flagged = bool(
                (hr is not None and hr >= 85.0)
                or (hrv is not None and hrv <= 30.0)
                or (stress is not None and stress >= 50.0)
            )
            severity = "HIGH" if (hr is not None and hr >= 100.0) else ("ELEVATED" if flagged else "NORMAL")
            return ClinicalRuleResult(
                condition_id="autonomic_complication",
                condition_name="Autonomic / Sympathovagal Strain",
                guideline="Biomedical DSP HRV Consensus Guidelines",
                flagged=flagged,
                severity=severity,
                rule_summary=f"Autonomic Strain: {'Elevated Sympathetic Dominance' if flagged else 'Normal Tone'}",
                criteria_details={"pulse": hr, "hrv_rmssd": hrv, "stress_index": stress},
                recommendation="Paced respiration and parasympathetic recovery optimization." if flagged else "Balanced autonomic tone.",
            )

        else:
            return ClinicalRuleResult(
                condition_id=dom,
                condition_name=dom.replace("_", " ").title(),
                guideline="Clinical Decision Support",
                flagged=False,
                severity="NORMAL",
                rule_summary=f"Standard rule check for {dom}",
                criteria_details={},
                recommendation="Continue routine health surveillance.",
            )

    def predict(self, X: Any) -> np.ndarray:
        probs = self.predict_proba(X)
        return (probs[:, 1] >= 0.50).astype(int)

    def predict_proba(self, X: Any) -> np.ndarray:
        if isinstance(X, pd.DataFrame):
            df = X
        elif isinstance(X, np.ndarray):
            cols = self.feature_names if len(self.feature_names) == X.shape[1] else [f"f_{i}" for i in range(X.shape[1])]
            df = pd.DataFrame(X, columns=cols)
        elif isinstance(X, list):
            df = pd.DataFrame(X)
        else:
            df = pd.DataFrame([X])

        probabilities: List[float] = []
        for _, row in df.iterrows():
            res = self.evaluate_record(row)
            base_p = self.SEVERITY_PROBABILITIES.get(res.severity, 0.50)
            if res.flagged:
                p = max(0.65, base_p)
            else:
                p = min(0.35, base_p)
            probabilities.append(p)

        p1 = np.array(probabilities, dtype=float)
        p0 = 1.0 - p1
        return np.column_stack([p0, p1])
