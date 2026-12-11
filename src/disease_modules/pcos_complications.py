"""Honest Multi-System PCOS / PMOS Complication Context Engine (V12.0).

Research-surveillance and guideline-reference engine ONLY — NOT a diagnostic device.
- NEVER outputs a fabricated percentage risk score for any complication whose required
  clinical measurements are missing (explicitly returns `"CLINICAL_DATA_NEEDED"` and
  lists the exact guideline test required).
- Implements deterministic guideline-anchored alerts strictly on real entered values:
  1. Endometrial Hyperplasia Safety Alert (ACOG / 2023 PCOS Guideline): `days_since_last_period >= 90`
  2. Glycemic / Insulin Resistance (ADA 2024): real fasting glucose, HbA1c, and true
     `HOMA-IR = (fasting_glucose * fasting_insulin) / 405` (ONLY when both are entered)
  3. Cardiometabolic / Hypertension (ACC/AHA & IDF): real BP + lipids + waist/BMI only
  4. Sleep Apnea Screening: validated **STOP-BANG** score when questionnaire answers are provided.
"""
from __future__ import annotations

from typing import Any, Optional

from src.disease_modules.pcos_healing import _opt_float, compute_stop_bang_score


class PCOSComplicationContextEngine:
    VERSION = "12.0-honest-guideline-context"

    def _item(
        self,
        domain: str,
        status: str,
        finding: str,
        data_needed: str,
        source: str = "CLINICAL DATA",
        alert_level: str = "NONE",
    ) -> dict[str, Any]:
        return {
            "domain": domain,
            "status": status,
            "alert_level": alert_level,
            "risk_pct": None,  # Never fabricate percentage risk scores for guideline rules
            "finding": finding,
            "data_needed": data_needed,
            "source": source,
        }

    def evaluate(
        self,
        clinical: dict[str, Any] | None,
        feature: Any | None,
        history: list[Any] | None = None,
    ) -> list[dict[str, Any]]:
        del history
        c = dict(clinical or {})
        f = feature
        out: list[dict[str, Any]] = []

        # 1. Glycemic & Insulin Resistance (ADA 2024)
        glucose = _opt_float(c, "fasting_glucose", "fasting_glucose_mg_dl", "glucose_mg_dl", "glucose")
        insulin = _opt_float(c, "fasting_insulin_uIU_ml", "fasting_insulin", "insulin_uIU_ml", "insulin")
        hba1c = _opt_float(c, "hba1c_pct", "hba1c")
        homa_ir: Optional[float] = (
            round((glucose * insulin) / 405.0, 2)
            if (glucose is not None and insulin is not None)
            else None
        )

        if glucose is not None or hba1c is not None:
            parts = []
            alert = "LOW"
            if glucose is not None:
                parts.append(f"Fasting glucose {glucose:.1f} mg/dL")
                if glucose >= 126.0:
                    alert = "HIGH"
                    parts.append("meets ADA diabetes threshold (>=126)")
                elif glucose >= 100.0:
                    alert = "ELEVATED" if alert != "HIGH" else alert
                    parts.append("ADA prediabetes/IFG range (100–125)")
            if hba1c is not None:
                parts.append(f"HbA1c {hba1c:.1f}%")
                if hba1c >= 6.5:
                    alert = "HIGH"
                elif hba1c >= 5.7 and alert != "HIGH":
                    alert = "ELEVATED"
            if homa_ir is not None:
                parts.append(f"True HOMA-IR {homa_ir:.2f}" + (" (>=2.5 IR)" if homa_ir >= 2.5 else " (<2.5 normal)"))
                if homa_ir >= 3.8:
                    alert = "HIGH"
                elif homa_ir >= 2.5 and alert != "HIGH":
                    alert = "ELEVATED"
            out.append(self._item(
                "Glycemic / Insulin Resistance (ADA 2024)",
                "MEASURED CONTEXT",
                "; ".join(parts) + ".",
                "Fasting Glucose, HbA1c, and Fasting Insulin (for HOMA-IR) or 75g OGTT as directed by clinician.",
                "USER / CLINICAL",
                alert_level=alert,
            ))
        else:
            out.append(self._item(
                "Glycemic / Insulin Resistance (ADA 2024)",
                "CLINICAL_DATA_NEEDED",
                "No fasting glucose or HbA1c entered.",
                "Fasting Plasma Glucose (mg/dL), HbA1c (%), and Fasting Insulin (µIU/mL) for true HOMA-IR.",
            ))

        # 2. Weight & Central Adiposity (South Asian / WHO & IDF)
        bmi = _opt_float(c, "bmi")
        whr = _opt_float(c, "waist_to_hip_ratio", "whr")
        waist_cm = _opt_float(c, "waist_cm")
        if bmi is not None or whr is not None or waist_cm is not None:
            parts = []
            alert = "LOW"
            if bmi is not None:
                parts.append(f"BMI {bmi:.1f} kg/m²")
                if bmi >= 27.5:
                    alert = "HIGH"
                elif bmi >= 23.0:
                    alert = "ELEVATED"
            if whr is not None:
                parts.append(f"WHR {whr:.2f}")
                if whr >= 0.85 and alert == "LOW":
                    alert = "ELEVATED"
            if waist_cm is not None:
                parts.append(f"Waist {waist_cm:.1f} cm")
                if waist_cm >= 80.0 and alert == "LOW":
                    alert = "ELEVATED"
            out.append(self._item(
                "Weight / Central Adiposity (South Asian / IDF)",
                "MEASURED CONTEXT",
                ", ".join(parts) + ".",
                "Clinical interpretation considering age, South Asian BMI/waist cutoffs, and metabolic profile.",
                "USER / CLINICAL",
                alert_level=alert,
            ))
        else:
            out.append(self._item(
                "Weight / Central Adiposity (South Asian / IDF)",
                "CLINICAL_DATA_NEEDED",
                "BMI, waist circumference, and WHR have not been entered.",
                "Height, weight (BMI), and waist/hip circumference.",
            ))

        # 3. Cardiometabolic / Hypertension (ACC/AHA & IDF)
        sys_bp = _opt_float(c, "systolic_bp", "sbp")
        dia_bp = _opt_float(c, "diastolic_bp", "dbp")
        if sys_bp is not None or dia_bp is not None:
            s_v = sys_bp or 0.0
            d_v = dia_bp or 0.0
            if s_v >= 140.0 or d_v >= 90.0:
                bp_alert, bp_cat = "HIGH", "ACC/AHA Stage 2 Hypertension range"
            elif s_v >= 130.0 or d_v >= 80.0:
                bp_alert, bp_cat = "ELEVATED", "ACC/AHA Stage 1 Hypertension range"
            elif s_v >= 120.0:
                bp_alert, bp_cat = "MODERATE", "ACC/AHA Elevated BP"
            else:
                bp_alert, bp_cat = "LOW", "ACC/AHA Normal BP"
            out.append(self._item(
                "Cardiovascular / Blood Pressure (ACC/AHA)",
                "MEASURED CONTEXT",
                f"Entered BP: {sys_bp if sys_bp is not None else '—'}/{dia_bp if dia_bp is not None else '—'} mmHg ({bp_cat}).",
                "Repeat standardized seated BP assessment and clinician interpretation.",
                "USER / CLINICAL",
                alert_level=bp_alert,
            ))
        else:
            out.append(self._item(
                "Cardiovascular / Blood Pressure (ACC/AHA)",
                "CLINICAL_DATA_NEEDED",
                "No blood-pressure measurement entered.",
                "Standardized seated blood pressure (SBP/DBP).",
            ))

        # 4. Fasting Lipid Panel (IDF)
        tg = _opt_float(c, "triglycerides_mg_dl", "triglycerides")
        hdl = _opt_float(c, "hdl_mg_dl", "hdl")
        ldl = _opt_float(c, "ldl_mg_dl", "ldl")
        if tg is not None or hdl is not None or ldl is not None:
            l_parts = []
            l_alert = "LOW"
            if tg is not None:
                l_parts.append(f"TG {tg:.0f} mg/dL")
                if tg >= 150.0:
                    l_alert = "ELEVATED"
            if hdl is not None:
                l_parts.append(f"HDL {hdl:.0f} mg/dL")
                if hdl < 50.0:
                    l_alert = "ELEVATED"
            if ldl is not None:
                l_parts.append(f"LDL {ldl:.0f} mg/dL")
                if ldl >= 130.0:
                    l_alert = "ELEVATED"
            out.append(self._item(
                "Lipids (IDF Cardiometabolic)",
                "MEASURED CONTEXT",
                "; ".join(l_parts) + ".",
                "Complete fasting lipid panel reviewed by clinician.",
                "USER / CLINICAL",
                alert_level=l_alert,
            ))
        else:
            out.append(self._item(
                "Lipids (IDF Cardiometabolic)",
                "CLINICAL_DATA_NEEDED",
                "No fasting lipid concentrations entered (wearables cannot measure lipids).",
                "Fasting Lipid Panel (Total Cholesterol, Triglycerides, HDL-C, LDL-C).",
            ))

        # 5. Endometrial Hyperplasia Safety Alert (ACOG / 2023 PCOS Guideline)
        cycle = c.get("cycle_irregular")
        days = _opt_float(c, "days_since_last_period")
        if cycle is not None or days is not None:
            parts = []
            e_alert = "LOW"
            e_status = "PATIENT-REPORTED CONTEXT"
            if cycle is not None:
                parts.append("irregular cycles" if cycle else "reported regular cycles")
                if cycle:
                    e_alert = "MODERATE"
            if days is not None:
                parts.append(f"{int(days)} days since last reported period")
                if days >= 90.0:
                    e_alert = "HIGH"
                    e_status = "SAFETY_ALERT_PROMPT_GYN_EVAL"
                    parts.append("ACOG/2023 SAFETY ALERT (>=90 days amenorrhea): prompt gynecologist evaluation advised for endometrial protection")
                elif days >= 45.0:
                    e_alert = "ELEVATED"
            out.append(self._item(
                "Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                e_status,
                "; ".join(parts) + ".",
                "Gynecological review and pelvic ultrasound endometrial assessment if amenorrhea >= 90 days.",
                "PATIENT-REPORTED",
                alert_level=e_alert,
            ))
        else:
            out.append(self._item(
                "Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                "CLINICAL_DATA_NEEDED",
                "Cycle history and days since last period not entered.",
                "Days since last menstrual period and typical inter-menstrual interval (days).",
            ))

        # 6. Obstructive Sleep Apnea Screening (Validated STOP-BANG Questionnaire)
        sb_score, _ = compute_stop_bang_score(c)
        if sb_score is not None:
            sb_alert = "HIGH" if sb_score >= 5 else ("MODERATE" if sb_score >= 3 else "LOW")
            out.append(self._item(
                "Obstructive Sleep Apnea Screening (STOP-BANG)",
                "MEASURED QUESTIONNAIRE",
                f"Validated STOP-BANG score: {sb_score}/8 ({sb_alert} OSA screening risk).",
                "Polysomnography (PSG) or Home Sleep Apnea Test (HSAT) if STOP-BANG >= 3.",
                "VALIDATED QUESTIONNAIRE",
                alert_level=sb_alert,
            ))
        else:
            out.append(self._item(
                "Obstructive Sleep Apnea Screening (STOP-BANG)",
                "CLINICAL_DATA_NEEDED",
                "STOP-BANG questionnaire answers not provided. Wrist SpO2 alone cannot screen for OSA.",
                "Validated STOP-BANG questionnaire (Snoring, Tiredness, Observed apnea, Pressure, BMI, Age, Neck, Gender).",
            ))

        # 7. Contextual Wearable Autonomic Physiology (never diagnostic)
        stress = getattr(f, "stress_index", None) if f is not None else None
        sleep = getattr(f, "sleep_probability", None) if f is not None else None
        activity = getattr(f, "activity_level", None) if f is not None else None
        if stress is not None or sleep is not None or activity is not None:
            vals = []
            if stress is not None:
                vals.append(f"stress-context {float(stress):.0f}/100")
            if sleep is not None:
                vals.append(f"sleep-state estimate {float(sleep):.0f}%")
            if activity is not None:
                vals.append(f"activity {float(activity):.0f}/100")
            out.append(self._item(
                "Autonomic / Wearable Context",
                "RESEARCH PHYSIOLOGY",
                ", ".join(vals) + ". Contextual wearable physiology only — not a complication diagnosis.",
                "Clinical review when symptoms suggest autonomic dysfunction.",
                "WEARABLE + RESEARCH",
            ))
        else:
            out.append(self._item(
                "Autonomic / Wearable Context",
                "CLINICAL_DATA_NEEDED",
                "No reliable wearable feature window available.",
                "Clean wearable recording or clinical autonomic review when symptomatic.",
                "WEARABLE",
            ))

        out.append(self._item(
            "Androgenic / Dermatologic",
            "CLINICAL_DATA_NEEDED",
            "Wearables cannot measure serum androgens directly.",
            "Clinical mFG hirsutism score and biochemical androgen panel (Total/Free T, DHEA-S, SHBG) when indicated.",
        ))

        out.append(self._item(
            "Psychological Wellbeing (2023 PCOS Guideline)",
            "CLINICAL_DATA_NEEDED",
            "Workstation does not diagnose anxiety or depression.",
            "Validated PHQ-9 / GAD-7 screening and clinical follow-up when indicated.",
        ))

        return out
