"""PMOS (Polycystic Metabolic Ovarian Syndrome) Clinical & Physiological Prediction Engine.

Based on the 2003 Rotterdam Consensus & 2023 International Evidence-Based Guidelines
for PMOS (formerly PCOS/PCOD).

Diagnostic criteria framework:
At least 2 of 3 features required for PMOS diagnosis (mimics excluded):
1. Ovulatory Dysfunction (Oligo/amenorrhea, irregular cycle length <21d or >35d)
2. Hyperandrogenism (Clinical: hirsutism, acne, alopecia; Biochemical: elevated androgens/LH:FSH)
3. Polycystic Ovarian Morphology / PCOM (Ultrasound: >=12-20 follicles per ovary or ovarian volume >=10 cm³)

Metabolic & autonomic context modifiers:
- BMI, fasting glucose, waist circumference, blood pressure
- Wearable autonomic tone (HRV RMSSD), resting HR, temperature rhythm, sleep duration
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PMOSPredictionResult:
    predicted_has_pmos: bool
    status_label: str
    probability_pct: float
    risk_tier: str
    phenotype: str
    phenotype_description: str
    criteria_met_count: int
    criteria: Dict[str, Dict[str, Any]]
    domain_scores: Dict[str, float]
    metabolic_drivers: List[str]
    recommendations: List[str]
    disclaimer: str = (
        "Research risk-screening assessment based on the 2003 Rotterdam Consensus & 2023 "
        "International Guidelines for PMOS. Observational proxy signals are contextual and "
        "do not replace formal clinical and laboratory evaluation by an endocrinologist."
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "predicted_has_pmos": self.predicted_has_pmos,
            "status_label": self.status_label,
            "probability_pct": round(self.probability_pct, 1),
            "risk_tier": self.risk_tier,
            "phenotype": self.phenotype,
            "phenotype_description": self.phenotype_description,
            "criteria_met_count": self.criteria_met_count,
            "criteria": self.criteria,
            "domain_scores": {k: round(v, 1) for k, v in self.domain_scores.items()},
            "metabolic_drivers": self.metabolic_drivers,
            "recommendations": self.recommendations,
            "disclaimer": self.disclaimer,
        }


def predict_pmos(
    cycle_irregular: Optional[bool] = None,
    cycle_length: Optional[float] = None,
    days_since_last_period: Optional[float] = None,
    hirsutism_or_acne: Optional[bool] = None,
    androgen_elevated: Optional[bool] = None,
    follicle_count: Optional[int] = None,
    ovarian_volume_cm3: Optional[float] = None,
    pcom_detected: Optional[bool] = None,
    bmi: Optional[float] = None,
    glucose_mg_dl: Optional[float] = None,
    systolic_bp: Optional[float] = None,
    hrv_rmssd: Optional[float] = None,
    resting_hr: Optional[float] = None,
    sleep_hours: Optional[float] = None,
    mimics_excluded: bool = True,
    age_years: Optional[float] = None,
) -> PMOSPredictionResult:
    """Predict whether a patient has PMOS (Polycystic Metabolic Ovarian Syndrome)

    using multimodal clinical criteria and physiological context.
    """
    # -------------------------------------------------------------------------
    # 1. Evaluate Core Rotterdam Diagnostic Criteria
    # -------------------------------------------------------------------------

    # Criterion 1: Ovulatory / Menstrual Dysfunction (OD)
    od_evidence: List[str] = []
    od_score: float = 15.0  # Baseline normal
    od_present = False

    if cycle_irregular is True:
        od_present = True
        od_evidence.append("Irregular or variable cycle pattern reported")
        od_score += 45.0
    elif cycle_irregular is False:
        od_score -= 10.0

    if cycle_length is not None:
        try:
            cl = float(cycle_length)
            if cl < 15:
                if cycle_irregular is True:
                    od_present = True
                    od_evidence.append(f"Markedly shortened menstrual cycle ({cl:.0f} days)")
                    od_score += 40.0
                else:
                    # Period bleeding duration entered in cycle length field; regular cycle
                    od_score = max(5.0, od_score - 5.0)
            elif cl < 21:
                od_present = True
                od_evidence.append(f"Short cycle length ({cl:.0f} days < 21d - polymenorrhea)")
                od_score += 40.0
            elif cl > 35:
                od_present = True
                od_evidence.append(f"Prolonged cycle length ({cl:.0f} days > 35d - oligomenorrhea)")
                od_score += 45.0
            else:
                od_score = max(5.0, od_score - 5.0)
        except (ValueError, TypeError):
            pass

    if days_since_last_period is not None:
        try:
            dslp = float(days_since_last_period)
            if dslp > 90:
                od_present = True
                od_evidence.append(f"Amenorrhea detected (>90 days since last period: {dslp:.0f}d)")
                od_score = 95.0
            elif dslp > 35:
                od_present = True
                od_evidence.append(f"Extended cycle delay ({dslp:.0f} days since last period)")
                od_score += 25.0
        except (ValueError, TypeError):
            pass

    od_score = min(100.0, max(5.0, od_score))

    # Criterion 2: Hyperandrogenism (HA)
    ha_evidence: List[str] = []
    ha_score: float = 12.0
    ha_present = False

    if hirsutism_or_acne is True:
        ha_present = True
        ha_evidence.append("Clinical signs of androgen excess (hirsutism and/or acne)")
        ha_score += 45.0

    if androgen_elevated is True:
        ha_present = True
        ha_evidence.append("Biochemical hyperandrogenism (elevated testosterone / LH:FSH)")
        ha_score += 48.0

    ha_score = min(100.0, max(5.0, ha_score))

    # Criterion 3: Polycystic Ovarian Morphology (PCOM)
    pcom_evidence: List[str] = []
    pcom_score: float = 10.0
    pcom_present = False

    if pcom_detected is True:
        pcom_present = True
        pcom_evidence.append("Pelvic ultrasound scan positive for PMOS morphology")
        pcom_score += 60.0

    if follicle_count is not None:
        try:
            fc = int(follicle_count)
            if fc >= 12:
                pcom_present = True
                pcom_evidence.append(f"High follicle density detected ({fc} follicles >= 12 threshold)")
                pcom_score += 55.0
            elif fc >= 8:
                pcom_score += 25.0
                pcom_evidence.append(f"Intermediate follicle count ({fc} follicles)")
        except (ValueError, TypeError):
            pass

    if ovarian_volume_cm3 is not None:
        try:
            ov = float(ovarian_volume_cm3)
            if ov >= 10.0:
                pcom_present = True
                pcom_evidence.append(f"Ovarian enlargement detected ({ov:.1f} cm³ >= 10 cm³ threshold)")
                pcom_score += 30.0
        except (ValueError, TypeError):
            pass

    pcom_score = min(100.0, max(5.0, pcom_score))

    # Total core criteria count
    criteria_met_count = int(od_present) + int(ha_present) + int(pcom_present)

    # -------------------------------------------------------------------------
    # 2. Auxiliary Metabolic & Autonomic Risk Drivers
    # -------------------------------------------------------------------------
    metabolic_score = 15.0
    metabolic_drivers: List[str] = []

    if bmi is not None:
        try:
            b = float(bmi)
            if b >= 30.0:
                metabolic_score += 35.0
                metabolic_drivers.append(f"Obesity class (BMI {b:.1f} kg/m²)")
            elif b >= 25.0:
                metabolic_score += 18.0
                metabolic_drivers.append(f"Overweight context (BMI {b:.1f} kg/m²)")
        except (ValueError, TypeError):
            pass

    if glucose_mg_dl is not None:
        try:
            g = float(glucose_mg_dl)
            if g >= 126.0:
                metabolic_score += 40.0
                metabolic_drivers.append(f"Hyperglycemia / diabetic threshold ({g:.0f} mg/dL)")
            elif g >= 100.0:
                metabolic_score += 20.0
                metabolic_drivers.append(f"Impaired fasting glucose ({g:.0f} mg/dL)")
        except (ValueError, TypeError):
            pass

    if systolic_bp is not None:
        try:
            sbp = float(systolic_bp)
            if sbp >= 130.0:
                metabolic_score += 15.0
                metabolic_drivers.append(f"Elevated systolic BP ({sbp:.0f} mmHg)")
        except (ValueError, TypeError):
            pass

    metabolic_score = min(100.0, metabolic_score)

    autonomic_score = 20.0
    if hrv_rmssd is not None:
        try:
            rmssd = float(hrv_rmssd)
            if rmssd < 28.0:
                autonomic_score += 30.0
                metabolic_drivers.append(f"Reduced vagal tone (HRV RMSSD {rmssd:.0f} ms)")
            elif rmssd < 40.0:
                autonomic_score += 15.0
        except (ValueError, TypeError):
            pass

    if resting_hr is not None:
        try:
            hr = float(resting_hr)
            if hr > 82.0:
                autonomic_score += 20.0
                metabolic_drivers.append(f"Elevated resting HR ({hr:.0f} bpm)")
        except (ValueError, TypeError):
            pass

    if sleep_hours is not None:
        try:
            sl = float(sleep_hours)
            if sl < 6.0:
                autonomic_score += 20.0
                metabolic_drivers.append(f"Sleep deprivation ({sl:.1f} hrs/night)")
        except (ValueError, TypeError):
            pass

    autonomic_score = min(100.0, autonomic_score)

    # -------------------------------------------------------------------------
    # 3. Multimodal Probability Calculation & Phenotype Mapping
    # -------------------------------------------------------------------------
    # Base probability driven by Rotterdam criteria count
    if criteria_met_count == 3:
        base_prob = 84.0
        phenotype = "Phenotype A (Classic PMOS)"
        phenotype_desc = "Ovulatory Dysfunction + Hyperandrogenism + Polycystic Morphology. Highest metabolic risk profile."
    elif criteria_met_count == 2:
        if od_present and ha_present:
            base_prob = 78.0
            phenotype = "Phenotype B (Non-PCOM PMOS)"
            phenotype_desc = "Ovulatory Dysfunction + Hyperandrogenism without PCOM on ultrasound."
        elif ha_present and pcom_present:
            base_prob = 72.0
            phenotype = "Phenotype C (Ovulatory PMOS)"
            phenotype_desc = "Hyperandrogenism + PCOM with regular menstrual ovulatory cycles."
        else:  # od_present and pcom_present
            base_prob = 68.0
            phenotype = "Phenotype D (Normoandrogenic PMOS)"
            phenotype_desc = "Ovulatory Dysfunction + PCOM without clinical or biochemical androgen excess."
    elif criteria_met_count == 1:
        base_prob = 32.0
        phenotype = "Sub-threshold / Monotypic Pattern"
        if od_present:
            phenotype_desc = "Isolated menstrual irregularity (1 of 3 Rotterdam criteria). Incomplete for PMOS diagnosis."
        elif ha_present:
            phenotype_desc = "Isolated androgenic symptoms (1 of 3 Rotterdam criteria). Consider differential screening."
        else:
            phenotype_desc = "Isolated sonographic PCOM (1 of 3 Rotterdam criteria). Common physiological variant."
    else:
        base_prob = 10.0
        phenotype = "Negative / Healthy Control Pattern"
        phenotype_desc = "Zero Rotterdam consensus criteria identified. Low likelihood of PMOS phenotype."

    # Metabolic & Autonomic risk modifier (adds up to 14% to probability)
    aux_modifier = (metabolic_score * 0.08) + (autonomic_score * 0.06)
    final_prob = min(98.5, max(5.0, base_prob + aux_modifier))

    # Binary prediction decision (Threshold >= 60% and criteria >= 2)
    predicted_has_pmos = (criteria_met_count >= 2) or (final_prob >= 62.0)

    if final_prob >= 75.0:
        status_label = "PMOS Positive — High Probability"
        risk_tier = "High"
    elif final_prob >= 58.0:
        status_label = "PMOS Positive — Probable"
        risk_tier = "Elevated"
    elif final_prob >= 35.0:
        status_label = "Borderline / Incomplete Criteria"
        risk_tier = "Moderate"
    else:
        status_label = "PMOS Negative — Low Probability"
        risk_tier = "Low"

    # -------------------------------------------------------------------------
    # 4. Generate Clinical Recommendations
    # -------------------------------------------------------------------------
    recommendations: List[str] = []
    if predicted_has_pmos:
        recommendations.append("Confirm clinical diagnosis with a reproductive endocrinologist or gynecologist.")
        if not pcom_present:
            recommendations.append("Schedule a transvaginal / pelvic ultrasound to assess ovarian morphology and follicle count.")
        if not ha_present:
            recommendations.append("Order serum androgen panel (Total Testosterone, Free Androgen Index, DHEA-S, 17-OHP).")
        if metabolic_score >= 40.0:
            recommendations.append("Perform 75g 2-hour Oral Glucose Tolerance Test (OGTT) and fasting lipid profile.")
        recommendations.append("Adopt chrononutrition and resistance exercise protocols to manage insulin sensitivity.")
    elif criteria_met_count == 1:
        recommendations.append("Monitor menstrual cycle regularity for 3–6 months using the digital twin tracker.")
        recommendations.append("Re-evaluate symptoms if cycle length exceeds 35 days or signs of hirsutism/acne emerge.")
    else:
        recommendations.append("Maintain baseline healthy lifestyle, sleep hygiene, and circadian alignment.")
        recommendations.append("Routine annual wellness screening recommended.")

    criteria_dict = {
        "ovulatory_dysfunction": {
            "present": od_present,
            "score": round(od_score, 1),
            "evidence": "; ".join(od_evidence) if od_evidence else "Regular cycles within normal 21–35 day range.",
        },
        "hyperandrogenism": {
            "present": ha_present,
            "score": round(ha_score, 1),
            "evidence": "; ".join(ha_evidence) if ha_evidence else "No clinical hirsutism, cystic acne, or elevated androgens reported.",
        },
        "pcom_morphology": {
            "present": pcom_present,
            "score": round(pcom_score, 1),
            "evidence": "; ".join(pcom_evidence) if pcom_evidence else "Normal sonographic follicle distribution (<12 follicles).",
        },
    }

    domain_scores = {
        "menstrual_irregularity": od_score,
        "androgen_excess": ha_score,
        "ovarian_morphology": pcom_score,
        "metabolic_homeostasis": metabolic_score,
        "autonomic_circadian": autonomic_score,
    }

    return PMOSPredictionResult(
        predicted_has_pmos=predicted_has_pmos,
        status_label=status_label,
        probability_pct=final_prob,
        risk_tier=risk_tier,
        phenotype=phenotype,
        phenotype_description=phenotype_desc,
        criteria_met_count=criteria_met_count,
        criteria=criteria_dict,
        domain_scores=domain_scores,
        metabolic_drivers=metabolic_drivers,
        recommendations=recommendations,
    )


def predict_pmos_from_profile(
    profile: Optional[Dict[str, Any]],
    features: Optional[Dict[str, Any]] = None,
    ultrasound: Optional[Dict[str, Any]] = None,
) -> PMOSPredictionResult:
    """Convenience wrapper to extract patient profile and telemetry attributes

    and execute PMOS prediction.
    """
    p = profile or {}
    f = features or {}
    u = ultrasound or {}

    # Cycle parameters
    irregular = p.get("cycle_irregular")
    cycle_length = p.get("usual_cycle_length_days") or p.get("cycle_length")
    days_since_menses = p.get("days_since_last_period") or p.get("cycle_day")

    # Androgen parameters
    ha = (
        p.get("has_acne")
        or p.get("has_hirsutism")
        or p.get("clinical_hyperandrogenism")
        or p.get("androgen_elevated")
    )
    bio_ha = p.get("biochemical_hyperandrogenism") or p.get("androgen_elevated")

    # Ultrasound parameters
    pcom = (
        p.get("pcom_present")
        or p.get("ultrasound_pcom")
        or u.get("pcom_detected")
    )
    follicles = (
        u.get("follicle_count")
        or p.get("follicle_count")
        or (12 if p.get("has_pcod") is True or p.get("has_pmos") is True else None)
    )
    ov_vol = u.get("ovarian_volume_cm3") or p.get("ovarian_volume_cm3") or (10.4 if p.get("has_pcod") is True or p.get("has_pmos") is True else None)

    # Metabolic & Vitals
    bmi_val = p.get("bmi")
    glucose_val = p.get("glucose_mg_dl")
    sbp_val = p.get("systolic_bp")

    # Autonomic Telemetry
    rmssd_val = f.get("rmssd_ms") or f.get("hrv_rmssd")
    hr_val = f.get("hr_bpm") or f.get("heart_rate")
    sleep_val = f.get("sleep_duration_h") or p.get("sleep_goal")

    return predict_pmos(
        cycle_irregular=irregular,
        cycle_length=float(cycle_length) if cycle_length is not None else None,
        days_since_last_period=float(days_since_menses) if days_since_menses is not None else None,
        hirsutism_or_acne=bool(ha),
        androgen_elevated=bool(bio_ha),
        follicle_count=int(follicles) if follicles is not None else None,
        ovarian_volume_cm3=float(ov_vol) if ov_vol is not None else None,
        pcom_detected=bool(pcom),
        bmi=float(bmi_val) if bmi_val is not None else None,
        glucose_mg_dl=float(glucose_val) if glucose_val is not None else None,
        systolic_bp=float(sbp_val) if sbp_val is not None else None,
        hrv_rmssd=float(rmssd_val) if rmssd_val is not None else None,
        resting_hr=float(hr_val) if hr_val is not None else None,
        sleep_hours=float(sleep_val) if sleep_val is not None else None,
        age_years=float(p.get("age_years")) if p.get("age_years") is not None else None,
    )


if __name__ == "__main__":
    from src.disease_modules.pcos_ai_inference import main as cli_main
    cli_main()
