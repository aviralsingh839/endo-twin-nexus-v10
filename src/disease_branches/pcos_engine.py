"""PCOS & Reproductive-Endocrine Engine for ENDO-TWIN NEXUS (V12.0).

Research / risk-screening prototype ONLY — NOT a clinical diagnostic device.

Key V12.0 Scientific Honesty Upgrades:
1. ZERO `is_healthy` / `has_pcod` peeking: never fabricates default lab values
   (LH, FSH, AMH, Free/Total Testosterone, DHEA-S, Insulin, SHBG, Follicles,
   Ovarian Volume) or hardcoded probability scores (`7.5` / `crit_count * 30`).
2. Computes `homa_ir = (fasting_glucose * fasting_insulin) / 405` ONLY when BOTH
   real fasting glucose AND real fasting insulin are entered (never hardcodes
   `glucose = 92.0`; fixes the previous `NameError` that silently crashed ML inference).
3. Strictly separates `cycle_interval_days` (inter-menstrual interval 21–90+ days)
   from `bleeding_duration_days` (menstrual bleeding duration 2–12 days).
4. Wires `PCOSEngine.evaluate()` directly to the calibrated, Tier-Routed Split-Conformal
   ML predictor (`PCOSAIPredictor`), surfacing `selected_tier`,
   `calibrated_probability_clinic`, `calibrated_probability_population`,
   `prediction_set`, and `conformal_verdict`.
5. Replaces fabricated personalized claims in `DEFAULT_HABIT_IMPACTS` with honest
   literature-note labels unless measured longitudinally from the user's own history.
"""
from __future__ import annotations

import datetime
import json
import math
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.disease_modules.pcos_ai_inference import (
    PCOSAIPredictor,
    extract_bleeding_duration_days,
    extract_cycle_interval_days,
)
from src.disease_modules.pcos_healing import PCODComplicationsAndHealingEngine, _opt_float
from src.disease_modules.hormonal_neural_ode import MechanisticHPOAxisODESimulator
from src.disease_modules.longitudinal_forecaster import LongitudinalForecaster
from src.disease_modules.counterfactual_recourse import CounterfactualRecourseEngine
from src.utils.pdf_clinical_dossier import ClinicalDossierPDFGenerator
from core.interoperability.fhir_exporter import FHIRExporter


@dataclass
class PCOSAssessmentResult:
    """Complete screening, Rotterdam criteria, daily context, and surveillance result for PCOS."""
    # Core Calibrated ML & Rotterdam Foundation:
    probability_pct: float
    risk_tier: str
    phenotype: str
    rotterdam_criteria_met: int  # 0 to 3
    rotterdam_details: Dict[str, Any]
    lh_fsh_ratio: Optional[float]
    ovulation_detected: bool
    expected_next_menses_day: float
    remission_score_pct: Optional[float]
    clinical_recommendation: str

    # Daily Engagement & Physiological Context Metrics:
    hormonal_recovery_pct: float
    recovery_status: str
    daily_strain_target: float
    workout_coach_category: str
    workout_coach_advice: str
    cycle_day: int
    cycle_length: int                    # Inter-menstrual cycle interval (days)
    cycle_phase: str
    follicular_arrest_detected: bool

    # Circadian Reference Gates:
    morning_light_target_min: int
    caffeine_cutoff_time: str
    caffeine_advice: str
    evening_digestive_cutoff: str
    digestive_advice: str
    post_meal_walk_coaching: str

    # Habit & Supplement Evidence Notes:
    active_habits: List[str]
    habit_attribution: Dict[str, str]

    # Disease-Specific Clinical Features (None when not entered — never fabricated!):
    ultrasound_follicle_count: Optional[int]
    ovarian_volume_cm3: Optional[float]
    pcom_detected: Optional[bool]
    endocrine_labs: Dict[str, Any]
    hpo_trajectory_sample: List[Dict[str, Any]]
    calculation_time_ms: float = 0.0

    # V12.0 Tier-Routed Calibrated + Split-Conformal ML Fields:
    selected_tier: str = "tier_a"
    calibrated_probability_clinic: Optional[float] = None
    calibrated_probability_population: Optional[float] = None
    prediction_set: List[int] = field(default_factory=lambda: [0, 1])
    conformal_verdict: str = "UNCERTAIN_ABSTAIN_NEEDS_TEST"
    bleeding_duration_days: Optional[float] = None
    cycle_interval_days: Optional[float] = None
    trend_status: str = "INSUFFICIENT_HISTORY_BASELINE_ONLY"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "probability_pct": round(self.probability_pct, 1),
            "calibrated_probability_clinic": round(self.calibrated_probability_clinic, 4) if self.calibrated_probability_clinic is not None else None,
            "calibrated_probability_population": round(self.calibrated_probability_population, 4) if self.calibrated_probability_population is not None else None,
            "selected_tier": self.selected_tier,
            "prediction_set": self.prediction_set,
            "conformal_verdict": self.conformal_verdict,
            "risk_tier": self.risk_tier,
            "phenotype": self.phenotype,
            "rotterdam_criteria_met": self.rotterdam_criteria_met,
            "rotterdam_details": self.rotterdam_details,
            "lh_fsh_ratio": round(self.lh_fsh_ratio, 2) if self.lh_fsh_ratio is not None else None,
            "ovulation_detected": self.ovulation_detected,
            "expected_next_menses_day": round(self.expected_next_menses_day, 1),
            "remission_score_pct": round(self.remission_score_pct, 1) if self.remission_score_pct is not None else None,
            "trend_status": self.trend_status,
            "clinical_recommendation": self.clinical_recommendation,
            "hormonal_recovery_pct": round(self.hormonal_recovery_pct, 1),
            "recovery_status": self.recovery_status,
            "daily_strain_target": round(self.daily_strain_target, 1),
            "workout_coach_category": self.workout_coach_category,
            "workout_coach_advice": self.workout_coach_advice,
            "cycle_day": self.cycle_day,
            "cycle_length": self.cycle_length,
            "cycle_interval_days": self.cycle_interval_days,
            "bleeding_duration_days": self.bleeding_duration_days,
            "cycle_phase": self.cycle_phase,
            "follicular_arrest_detected": self.follicular_arrest_detected,
            "morning_light_target_min": self.morning_light_target_min,
            "caffeine_cutoff_time": self.caffeine_cutoff_time,
            "caffeine_advice": self.caffeine_advice,
            "evening_digestive_cutoff": self.evening_digestive_cutoff,
            "digestive_advice": self.digestive_advice,
            "post_meal_walk_coaching": self.post_meal_walk_coaching,
            "active_habits": self.active_habits,
            "habit_attribution": self.habit_attribution,
            "ultrasound_follicle_count": self.ultrasound_follicle_count,
            "ovarian_volume_cm3": round(self.ovarian_volume_cm3, 1) if self.ovarian_volume_cm3 is not None else None,
            "pcom_detected": self.pcom_detected,
            "endocrine_labs": self.endocrine_labs,
            "hpo_trajectory_sample": self.hpo_trajectory_sample,
            "calculation_time_ms": round(self.calculation_time_ms, 2),
        }


class PCOSEngine:
    """Honest Computational Modeling Engine for PCOS & Reproductive-Endocrine Screening."""

    VERSION = "12.0-honest-pcos-conformal"

    # Neutral literature evidence notes (NEVER claim fabricated personal HRV/insulin deltas
    # unless actually measured across the user's own longitudinal history).
    DEFAULT_HABIT_IMPACTS = {
        "Inositol (40:1)": (
            "General evidence note (not yet measured in your history): Myo-inositol / D-chiro-inositol "
            "is studied as an adjunct for insulin sensitivity in PCOS (2023 Guideline notes limited-to-moderate evidence). "
            "Log longitudinal check-ins to evaluate personal response."
        ),
        "Spearmint Tea": (
            "General evidence note (not yet measured in your history): Small preliminary trials have examined "
            "spearmint tea for mild anti-androgenic effects; larger clinical trials are still needed."
        ),
        "Metformin": (
            "General evidence note (prescription therapy — clinician-managed): Metformin is an established "
            "guideline option for metabolic/insulin-resistance management in PCOS under physician supervision."
        ),
        "Magnesium": (
            "General evidence note (not yet measured in your history): Observational studies associate adequate "
            "magnesium intake with sleep quality and glycemic health; personal impact requires longitudinal tracking."
        ),
        "Seed Cycling": (
            "General evidence note (not yet measured in your history): Popular nutritional practice, though "
            "rigorous randomized clinical trial evidence for hormonal regulation remains limited."
        ),
        "Dairy-Free": (
            "General evidence note (not yet measured in your history): Dietary trigger responses vary widely "
            "between individuals; track symptoms longitudinally before making restrictive dietary changes."
        ),
    }

    def __init__(self):
        self.healing_engine = PCODComplicationsAndHealingEngine()
        self.hormonal_ode = MechanisticHPOAxisODESimulator()
        self.longitudinal_forecaster = LongitudinalForecaster()
        self.counterfactual_engine = CounterfactualRecourseEngine()
        self._pdf_generator = None
        self.ai_predictor: Optional[PCOSAIPredictor] = None
        self._load_ai_model()

    def _load_ai_model(self):
        try:
            self.ai_predictor = PCOSAIPredictor()
        except Exception:
            self.ai_predictor = None

    @property
    def pdf_generator(self) -> ClinicalDossierPDFGenerator:
        if self._pdf_generator is None:
            self._pdf_generator = ClinicalDossierPDFGenerator()
        return self._pdf_generator

    def evaluate(
        self,
        profile: Dict[str, Any],
        telemetry: Optional[Dict[str, Any]] = None,
        feature_history: Optional[List[Dict[str, Any]]] = None,
        logged_habits: Optional[List[str]] = None,
    ) -> PCOSAssessmentResult:
        """Evaluate Rotterdam criteria, Tier-Routed Calibrated ML risk, longitudinal trend, and ODE context."""
        start_t = time.perf_counter()
        p = dict(profile or {})
        t = dict(telemetry or {})

        # 1. Extract ONLY real entered endocrine labs (ZERO is_healthy/has_pcod peeking or fake defaults!)
        lh = _opt_float(p, "lh_miu_ml", "lh_mIU_ml", "lh")
        fsh = _opt_float(p, "fsh_miu_ml", "fsh_mIU_ml", "fsh")
        ratio: Optional[float] = (float(lh / fsh) if (lh is not None and fsh is not None and fsh > 0.1) else None)

        free_t = _opt_float(p, "free_testosterone_pg_ml", "free_testosterone")
        total_t = _opt_float(p, "serum_testosterone_ng_dl", "total_testosterone_ng_dl", "testosterone_ng_dl", "total_testosterone")
        dhea_s = _opt_float(p, "dhea_s_ug_dl", "dheas_ug_dl", "dhea_s", "dheas")
        fasting_ins = _opt_float(p, "fasting_insulin_uIU_ml", "fasting_insulin", "insulin_uIU_ml", "insulin")
        fasting_glu = _opt_float(p, "fasting_glucose", "fasting_glucose_mg_dl", "glucose_mg_dl", "glucose")
        amh = _opt_float(p, "amh_ng_ml", "amh")
        shbg = _opt_float(p, "shbg_nmol_l", "shbg")

        # Compute HOMA-IR ONLY when BOTH real fasting glucose and real fasting insulin are entered!
        homa_ir: Optional[float] = (
            round((fasting_glu * fasting_ins) / 405.0, 2)
            if (fasting_glu is not None and fasting_ins is not None)
            else None
        )

        # 2. Cycle Metrics (strict separation of cycle_interval_days vs bleeding_duration_days)
        lp_str = p.get("last_period_date")
        if lp_str:
            try:
                lp_d = datetime.datetime.strptime(str(lp_str).split("T")[0], "%Y-%m-%d").date()
                cycle_day = max(1, (datetime.date.today() - lp_d).days + 1)
            except Exception:
                cycle_day = int(_opt_float(p, "cycle_day", "days_since_last_period") or 14)
        else:
            cycle_day = int(_opt_float(p, "cycle_day", "days_since_last_period") or 14)

        cycle_interval = extract_cycle_interval_days(p)
        bleeding_duration = extract_bleeding_duration_days(p)
        cycle_len = int(round(cycle_interval)) if cycle_interval is not None else 28

        irr_raw = p.get("cycle_irregular", p.get("menstrual_irregularity"))
        if irr_raw is not None:
            is_irregular = bool(irr_raw)
        elif cycle_interval is not None:
            is_irregular = bool(cycle_interval > 35.0 or (15.0 <= cycle_interval < 21.0))
        else:
            is_irregular = False

        # 3. Real Ultrasound & Ovarian Morphology (None when not entered — never fabricated!)
        f_direct = _opt_float(p, "follicle_count", "ultrasound_follicle_count")
        f_l = _opt_float(p, "follicles_l", "follicles_left", "Follicle No. (L)")
        f_r = _opt_float(p, "follicles_r", "follicles_right", "Follicle No. (R)")
        f_candidates = [v for v in (f_direct, f_l, f_r) if v is not None]
        follicle_count: Optional[int] = int(round(max(f_candidates))) if f_candidates else None
        ovarian_volume: Optional[float] = _opt_float(p, "ovarian_volume_cm3", "ovary_volume_cm3", "ovarian_volume")

        if follicle_count is not None or ovarian_volume is not None or amh is not None:
            pcom_detected: Optional[bool] = bool(
                (follicle_count is not None and follicle_count >= 12)
                or (ovarian_volume is not None and ovarian_volume >= 10.0)
                or (amh is not None and amh >= 5.0)
            )
        else:
            pcom_detected = None

        # 4. Rotterdam 2003 / 2023 Multi-Domain Assessment (strictly from real entered inputs)
        c1_ovulatory = bool(
            is_irregular
            or (cycle_interval is not None and (cycle_interval > 35.0 or 15.0 <= cycle_interval < 21.0))
            or (cycle_day > 35)
        )
        c2_androgen = bool(
            (ratio is not None and ratio >= 2.0)
            or bool(p.get("acne_present") or p.get("acne") or p.get("has_acne"))
            or bool(p.get("hirsutism_present") or p.get("hirsutism") or p.get("has_hirsutism"))
            or (total_t is not None and total_t >= 55.0)
            or (free_t is not None and free_t >= 4.0)
            or (dhea_s is not None and dhea_s >= 280.0)
        )
        c3_morphology = bool(pcom_detected is True)

        crit_count = sum([c1_ovulatory, c2_androgen, c3_morphology])
        rotterdam_details = {
            "criterion_1_ovulatory_dysfunction": c1_ovulatory,
            "criterion_2_hyperandrogenism": c2_androgen,
            "criterion_3_polycystic_morphology": c3_morphology,
            "criteria_met_count": crit_count,
            "pcom_data_available": pcom_detected is not None,
        }

        if crit_count == 3:
            pheno = "Classic Rotterdam PCOS (Phenotype A - Full Triad)"
        elif c1_ovulatory and c2_androgen:
            pheno = "Hyperandrogenic Anovulatory PCOS (Phenotype B)"
        elif c2_androgen and c3_morphology:
            pheno = "Ovulatory PCOS (Phenotype C)"
        elif c1_ovulatory and c3_morphology:
            pheno = "Non-Hyperandrogenic PCOS (Phenotype D)"
        elif crit_count == 1:
            pheno = "Sub-threshold / 1 Rotterdam Criterion Met"
        else:
            pheno = "Normal Ovulatory Baseline (0/3 Rotterdam Criteria Met)"

        # 5. Real Calibrated Tier-Routed Split-Conformal ML Prediction (zero silent crashes!)
        ml_input: Dict[str, Any] = dict(p)
        if t.get("heart_rate") is not None and "pulse" not in ml_input and "Pulse rate(bpm)" not in ml_input:
            ml_input["pulse"] = t["heart_rate"]
        elif t.get("hr_bpm") is not None and "pulse" not in ml_input and "Pulse rate(bpm)" not in ml_input:
            ml_input["pulse"] = t["hr_bpm"]
        if cycle_interval is not None:
            ml_input["cycle_interval_days"] = cycle_interval
        if bleeding_duration is not None:
            ml_input["bleeding_duration_days"] = bleeding_duration

        if self.ai_predictor is not None:
            ml_res = self.ai_predictor.predict(ml_input)
            det = ml_res["pcos_detection"]
            prob = float(det["probability_pct"])
            p_clinic = float(det["calibrated_probability_clinic"])
            p_pop = float(det["calibrated_probability_population"])
            selected_tier = str(det["selected_tier"])
            pred_set = list(det["prediction_set"])
            conf_verdict = str(det["conformal_verdict"])
            tier = str(det["risk_tier"])
        else:
            # Explicit fail-closed fallback if model artifacts are absent on disk
            prob = 50.0
            p_clinic = None
            p_pop = None
            selected_tier = "model_unavailable"
            pred_set = [0, 1]
            conf_verdict = "UNCERTAIN_ABSTAIN_NEEDS_TEST"
            tier = "CLINICAL_DATA_NEEDED"

        # 6. Subsystem Invocations (Longitudinal Tracker, Continuous HPO ODE, Menses Forecaster)
        res_healing = self.healing_engine.evaluate_complications_and_healing(
            profile=p,
            telemetry=t,
            feature_history=feature_history,
        )
        sim_res = self.hormonal_ode.simulate_cycle(profile=p)
        nm_res = self.longitudinal_forecaster.forecast_next_menses(
            current_cycle_day=float(cycle_day),
            historical_cycle_mean=float(cycle_len),
            is_irregular=is_irregular,
        )

        # 7. Contextual Autonomic Recovery (uses real telemetry when provided, neutral baseline otherwise)
        hrv_rmssd = _opt_float(t, "hrv", "hrv_rmssd", "rmssd_ms") or _opt_float(p, "baseline_hrv_rmssd")
        resting_hr = _opt_float(t, "heart_rate", "hr_bpm") or _opt_float(p, "resting_hr_bpm", "pulse")
        skin_temp = _opt_float(t, "temperature", "skin_temp_c") or _opt_float(p, "basal_temperature_c")

        recovery_pts = 50.0
        if hrv_rmssd is not None:
            if hrv_rmssd >= 55.0:
                recovery_pts += 22.0
            elif hrv_rmssd >= 42.0:
                recovery_pts += 12.0
            elif hrv_rmssd < 30.0:
                recovery_pts -= 18.0
        if resting_hr is not None:
            if resting_hr <= 62.0:
                recovery_pts += 18.0
            elif resting_hr <= 70.0:
                recovery_pts += 8.0
            elif resting_hr > 78.0:
                recovery_pts -= 16.0
        if skin_temp is not None and 36.2 <= skin_temp <= 36.8:
            recovery_pts += 10.0

        recovery_pct = min(98.0, max(15.0, recovery_pts))
        if hrv_rmssd is None and resting_hr is None:
            recovery_status = "⚪ Baseline Resilience (No Wearable Connected)"
        elif recovery_pct >= 75.0:
            recovery_status = "🟢 Optimal Hormonal Recovery"
        elif recovery_pct >= 50.0:
            recovery_status = "🟡 Moderate Resilience"
        else:
            recovery_status = "🔴 Adrenal Fatigue Alert"

        # 8. Continuous Cycle Phase & Workout Guidance (ZERO is_healthy override!)
        ovulation_detected = bool(sim_res.ovulation_occurred)
        follicular_arrest = bool(sim_res.follicular_arrest_detected or (ratio is not None and ratio >= 2.0 and not ovulation_detected))

        if cycle_day <= 5:
            cycle_phase = "Menstrual Phase"
        elif cycle_day <= 12:
            cycle_phase = "Follicular Phase (High Energy)"
        elif cycle_day <= 16:
            cycle_phase = "Anovulatory Arrest Alert" if follicular_arrest else "Fertile Window / Pre-Ovulatory"
        else:
            cycle_phase = "Luteal Phase (Simulated Progesterone Rise)" if ovulation_detected else "Prolonged Anovulatory Follicular Phase"

        if recovery_pct >= 70.0 and cycle_phase == "Follicular Phase (High Energy)" and not follicular_arrest:
            daily_strain = 14.5
            workout_cat = "⚡ High Energy / Heavy Lifting Day"
            workout_advice = "Follicular window with strong recovery: suitable for strength training and moderate intervals."
        elif recovery_pct < 50.0 or follicular_arrest or (ratio is not None and ratio >= 2.2):
            daily_strain = 8.0
            workout_cat = "🧘 Cortisol-Protective Day"
            workout_advice = "Elevated androgen/LH or fatigue context: prioritize Zone-2 brisk walking (30–40 min), yoga, or restorative strength."
        else:
            daily_strain = 11.2
            workout_cat = "⚖️ Balanced Functional Movement Day"
            workout_advice = "Moderate capacity: combine low-impact resistance training with mobility work."

        # 9. Honest Habit Evidence Notes (never fake personalized HRV/insulin claims!)
        active_habits = list(logged_habits) if logged_habits is not None else [
            "Inositol (40:1)", "Spearmint Tea", "Magnesium", "Seed Cycling"
        ]
        habit_attr = {
            h: self.DEFAULT_HABIT_IMPACTS[h]
            for h in active_habits
            if h in self.DEFAULT_HABIT_IMPACTS
        }

        # 10. Real Endocrine Labs Summary (None for any unentered lab — ZERO fabricated numbers!)
        endocrine_labs = {
            "free_testosterone_pg_ml": free_t,
            "total_testosterone_ng_dl": total_t,
            "dhea_s_ug_dl": dhea_s,
            "lh_miu_ml": lh,
            "fsh_miu_ml": fsh,
            "lh_fsh_ratio": round(ratio, 2) if ratio is not None else None,
            "fasting_glucose_mg_dl": fasting_glu,
            "fasting_insulin_uIU_ml": fasting_ins,
            "amh_ng_ml": amh,
            "shbg_nmol_l": shbg,
            "homa_ir": homa_ir,  # Strictly None unless BOTH real fasting glucose & real fasting insulin entered
        }

        # 11. Educational HPO-Axis Trajectory Sample (sourced directly from continuous RK4 ODE)
        lh_ratio_str = f"{ratio:.2f}:1" if ratio is not None else f"{sim_res.mean_lh_fsh_ratio:.2f}:1 (ODE sim)"
        hpo_traj = [
            {"day": "Day 3 (Early Follicular)", "lh_fsh": f"{sim_res.lh_concentration[min(3, len(sim_res.lh_concentration)-1)]:.1f}/{sim_res.fsh_concentration[min(3, len(sim_res.fsh_concentration)-1)]:.1f}", "e2_p4": f"E2 {sim_res.estradiol_concentration[min(3, len(sim_res.estradiol_concentration)-1)]:.0f} pg/mL", "state": "Follicle Recruitment (Educational ODE)"},
            {"day": "Day 9 (Mid Follicular)", "lh_fsh": f"{sim_res.lh_concentration[min(9, len(sim_res.lh_concentration)-1)]:.1f}/{sim_res.fsh_concentration[min(9, len(sim_res.fsh_concentration)-1)]:.1f}", "e2_p4": f"E2 {sim_res.estradiol_concentration[min(9, len(sim_res.estradiol_concentration)-1)]:.0f} pg/mL", "state": "Dominant Selection (Educational ODE)"},
            {"day": "Day 13 (Pre-Ovulatory)", "lh_fsh": f"Ratio {lh_ratio_str}", "e2_p4": f"E2 {sim_res.estradiol_concentration[min(13, len(sim_res.estradiol_concentration)-1)]:.0f} pg/mL", "state": "Pre-Ovulatory Maturation"},
            {"day": "Day 14 (Ovulation Gate)", "lh_fsh": "Peak Transition", "e2_p4": f"P4 {sim_res.progesterone_concentration[min(14, len(sim_res.progesterone_concentration)-1)]:.1f} ng/mL", "state": "Simulated Ovulation" if ovulation_detected else "Simulated Follicular Arrest"},
            {"day": "Day 21 (Mid Luteal)", "lh_fsh": "Luteal Basal", "e2_p4": f"P4 {sim_res.progesterone_concentration[min(21, len(sim_res.progesterone_concentration)-1)]:.1f} ng/mL", "state": "Simulated Luteal Surge" if ovulation_detected else "Simulated Anovulatory Deficit"},
            {"day": f"Day {nm_res.predicted_arrival_day:.0f} (Menses)", "lh_fsh": "Trough", "e2_p4": "Luteolysis Nadir", "state": f"Estimated Menses Day {nm_res.predicted_arrival_day:.0f}"},
        ]

        pop_str = f", Population-adjusted (10% prev): {p_pop*100:.1f}%" if p_pop is not None else ""
        recommendation = (
            f"Research Screening ({selected_tier.upper()}): {prob:.1f}% clinic risk{pop_str} | "
            f"Conformal Verdict: {conf_verdict} (Set {pred_set}). "
            f"Rotterdam: {crit_count}/3 ({pheno}). "
            f"Longitudinal Trend: {res_healing.trend_status}."
        )

        return PCOSAssessmentResult(
            probability_pct=prob,
            risk_tier=tier,
            phenotype=pheno,
            rotterdam_criteria_met=crit_count,
            rotterdam_details=rotterdam_details,
            lh_fsh_ratio=ratio,
            ovulation_detected=ovulation_detected,
            expected_next_menses_day=nm_res.predicted_arrival_day,
            remission_score_pct=res_healing.remission_score_pct,
            clinical_recommendation=recommendation,
            hormonal_recovery_pct=recovery_pct,
            recovery_status=recovery_status,
            daily_strain_target=daily_strain,
            workout_coach_category=workout_cat,
            workout_coach_advice=workout_advice,
            cycle_day=cycle_day,
            cycle_length=cycle_len,
            cycle_phase=cycle_phase,
            follicular_arrest_detected=follicular_arrest,
            morning_light_target_min=20,
            caffeine_cutoff_time="01:30 PM",
            caffeine_advice="General sleep-hygiene note: avoid caffeine within 8–10 hours of bedtime.",
            evening_digestive_cutoff="08:00 PM",
            digestive_advice="General circadian note: finishing meals ~3 hours before sleep supports sleep quality.",
            post_meal_walk_coaching="General metabolic note: a 10–15 minute post-meal walk supports healthy postprandial glucose handling.",
            active_habits=active_habits,
            habit_attribution=habit_attr,
            ultrasound_follicle_count=follicle_count,
            ovarian_volume_cm3=ovarian_volume,
            pcom_detected=pcom_detected,
            endocrine_labs=endocrine_labs,
            hpo_trajectory_sample=hpo_traj,
            calculation_time_ms=(time.perf_counter() - start_t) * 1000.0,
            selected_tier=selected_tier,
            calibrated_probability_clinic=p_clinic,
            calibrated_probability_population=p_pop,
            prediction_set=pred_set,
            conformal_verdict=conf_verdict,
            bleeding_duration_days=bleeding_duration,
            cycle_interval_days=cycle_interval,
            trend_status=res_healing.trend_status,
        )

    def parse_endocrine_lab_report(self, text: str) -> Dict[str, Any]:
        """Extract endocrine labs and ultrasound follicle metrics from clinical OCR/text."""
        t_low = text.lower()
        extracted: Dict[str, Any] = {}

        patterns = [
            ("free_testosterone_pg_ml", r"(?:free\s*testosterone|free\s*t)[\s:]+(\d{1,2}(?:\.\d+)?)", float),
            ("serum_testosterone_ng_dl", r"(?:total\s*testosterone|serum\s*testosterone|total\s*t)[\s:]+(\d{1,3}(?:\.\d+)?)", float),
            ("dhea_s_ug_dl", r"(?:dhea[- ]?s|dheas)[\s:]+(\d{1,4}(?:\.\d+)?)", float),
            ("lh_miu_ml", r"(?:lh|luteinizing\s*hormone)[\s:]+(\d{1,2}(?:\.\d+)?)", float),
            ("fsh_miu_ml", r"(?:fsh|follicle\s*stimulating\s*hormone)[\s:]+(\d{1,2}(?:\.\d+)?)", float),
            ("fasting_insulin_uIU_ml", r"(?:fasting\s*insulin|insulin)[\s:]+(\d{1,3}(?:\.\d+)?)", float),
            ("fasting_glucose", r"(?:fasting\s*(?:blood\s*)?(?:glucose|sugar)|fbs)[\s:]+(\d{2,3}(?:\.\d+)?)", float),
            ("amh_ng_ml", r"(?:amh|anti[- ]?m[uü]llerian)[\s:]+(\d{1,2}(?:\.\d+)?)", float),
            ("shbg_nmol_l", r"(?:shbg|sex\s*hormone\s*binding\s*globulin)[\s:]+(\d{1,3}(?:\.\d+)?)", float),
            ("follicle_count", r"(?:follicle\s*count|antral\s*follicles?|follicles?)[\s:]+(\d{1,2})", int),
            ("ovarian_volume_cm3", r"(?:ovarian\s*volume|ovary\s*volume)[\s:]+(\d{1,2}(?:\.\d+)?)", float),
        ]
        for key, pat, cast_fn in patterns:
            m = re.search(pat, t_low)
            if m:
                extracted[key] = cast_fn(m.group(1))
        return extracted

    def export_clinical_dossier(
        self,
        profile: Dict[str, Any],
        output_dir: Optional[Path] = None,
        physician_name: str = "Clinician Review Required (Research Prototype)",
    ) -> Dict[str, Path]:
        """Generate PDF screening dossier and FHIR R4 JSON bundle for clinician review."""
        target_dir = Path(output_dir) if output_dir else Path("data/reports/pcos")
        target_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        patient_id = profile.get("participant_id") or profile.get("patient_id") or "PT-PCOS-001"

        res = self.evaluate(profile=profile)

        pdf_path = target_dir / f"PCOS_Clinical_Dossier_{patient_id}_{timestamp}.pdf"
        ai_payload = {
            "pcos_detection": {
                "probability": res.probability_pct / 100.0,
                "calibrated_probability_population": res.calibrated_probability_population,
                "selected_tier": res.selected_tier,
                "conformal_verdict": res.conformal_verdict,
                "prediction_set": res.prediction_set,
                "risk_level": res.risk_tier,
                "phenotype": res.phenotype,
                "rotterdam_criteria_met": res.rotterdam_criteria_met,
            },
            "rotterdam_guideline_evaluation": res.rotterdam_details,
            "wearable_telemetry": {
                "hormonal_recovery": res.hormonal_recovery_pct,
                "daily_strain_target": res.daily_strain_target,
                "cycle_phase": res.cycle_phase,
            },
            "endocrine_labs": res.endocrine_labs,
            "ultrasound_findings": {
                "follicle_count": res.ultrasound_follicle_count,
                "ovarian_volume_cm3": res.ovarian_volume_cm3,
                "pcom_detected": res.pcom_detected,
            },
        }

        try:
            self.pdf_generator.generate_dossier(
                patient_info=profile,
                ai_result=ai_payload,
                output_path=pdf_path,
                physician_name=physician_name,
                clinic_name="ENDO-TWIN NEXUS Research Screening Prototype",
            )
        except Exception:
            pdf_path = target_dir / f"PCOS_Clinical_Dossier_{patient_id}_{timestamp}.txt"
            pdf_path.write_text(f"PCOS Screening Dossier\nPatient: {patient_id}\n{res.clinical_recommendation}\nLabs: {res.endocrine_labs}")

        fhir_path = target_dir / f"PCOS_FHIR_Bundle_{patient_id}_{timestamp}.json"
        entries = [
            {"resource": FHIRExporter.export_patient(profile)},
            {
                "resource": {
                    "resourceType": "Observation",
                    "status": "preliminary",
                    "code": {"text": "Rotterdam PCOS Consensus Criteria Met"},
                    "valueInteger": res.rotterdam_criteria_met,
                }
            },
        ]
        if res.lh_fsh_ratio is not None:
            entries.append({
                "resource": {
                    "resourceType": "Observation",
                    "status": "preliminary",
                    "code": {"text": "LH:FSH Ratio"},
                    "valueQuantity": {"value": round(res.lh_fsh_ratio, 2), "unit": "ratio"},
                }
            })
        fhir_bundle = {
            "resourceType": "Bundle",
            "type": "document",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "entry": entries,
        }
        fhir_path.write_text(json.dumps(fhir_bundle, indent=2), encoding="utf-8")

        return {"pdf": pdf_path, "fhir": fhir_path}
