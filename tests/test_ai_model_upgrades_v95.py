"""Comprehensive Test Suite for V9.5 AI Model Upgrades.

Verifies all 7 newly implemented advanced AI and prediction engines:
1. Multimodal AI Engine (Static Tabular + Continuous Timeseries Cross-Attention)
2. Longitudinal Forecaster (Time-to-Event Survival & 6-Month Complication Progression)
3. Hormonal Neural ODE (Mechanistic HPO Axis & Follicular Growth Kinetics)
4. Synthetic Cohort Generator (Conditional Tabular Generative Diffusion)
5. Counterfactual Recourse Engine (XAI 2.0 Actionable Optimization & What-If)
6. Bayesian Personal Twin Calibrator (Empirical Bayes Conjugate Updating)
7. Lab Report OCR Parser & Smart Clinical Imputer (Chemistry Extraction & HOMA-IR)
"""
from __future__ import annotations

import math
from pathlib import Path
import pytest
import numpy as np

from src.disease_modules.multimodal_ai import MultimodalAIEngine, MultimodalInferenceResult
from src.disease_modules.longitudinal_forecaster import LongitudinalForecaster, NextMensesForecast
from src.disease_modules.hormonal_neural_ode import HormonalNeuralODE, HormonalSimulationResult
from src.disease_modules.synthetic_cohort_generator import SyntheticCohortGenerator
from src.disease_modules.counterfactual_recourse import CounterfactualRecourseEngine
from src.personal_twin.bayesian_calibration import BayesianPersonalTwinCalibrator
from src.utils.lab_report_ocr import LabReportOCRParser


# -----------------------------------------------------------------------------
# 1. Multimodal AI Engine Tests
# -----------------------------------------------------------------------------
def test_multimodal_ai_fusion_with_wearable_timeseries():
    engine = MultimodalAIEngine()

    static_patient = {
        "age": 26,
        "bmi": 28.5,
        "cycle_length": 52,
        "cycle_irregular": True,
        "glucose": 114.0,
        "hirsutism": True,
        "acne": True,
        "follicles_l": 14,
    }

    # Simulate 24-hour continuous wearable telemetry
    timeseries_data = {
        "hrv_rmssd": [22.0, 24.5, 21.0, 23.0, 19.5, 20.2, 25.0, 24.0] * 5,  # Suppressed vagal tone
        "skin_temp": [35.2, 35.4, 35.6, 35.3] * 10,
        "room_temp": [22.0, 22.5, 22.1, 22.4] * 10,
        "gsr": [0.65, 0.72, 0.81, 0.69, 0.75] * 8,  # Elevated sympathetic arousal
        "lux": [55.0, 68.0, 72.0, 48.0] * 10,  # Nocturnal light exposure
        "heart_rate": [84.0, 86.0, 82.0, 85.0] * 10,
    }

    result = engine.evaluate_multimodal(static_patient, timeseries_data)

    assert isinstance(result, MultimodalInferenceResult)
    assert result.has_condition is True
    assert result.fused_probability_pct > 75.0
    assert result.dynamic_telemetry_quality >= 0.8
    assert result.confidence_interval[0] < result.fused_probability_pct < result.confidence_interval[1]
    assert "rmssd_nadir" in result.timeseries_features_evaluated
    assert "delta_t_mean" in result.timeseries_features_evaluated

    res_dict = result.to_dict()
    assert "fused_probability_pct" in res_dict
    assert "attention_weights" in res_dict


def test_multimodal_ai_graceful_fallback_without_timeseries():
    engine = MultimodalAIEngine()
    healthy_static = {
        "age": 25,
        "bmi": 21.8,
        "cycle_length": 28,
        "cycle_irregular": False,
        "glucose": 86.0,
        "hirsutism": False,
        "acne": False,
    }

    # No continuous timeseries provided
    result = engine.evaluate_multimodal(healthy_static, None)
    assert result.has_condition is False
    assert result.fused_probability_pct < 40.0
    assert result.attention_weights["static_clinical"] > result.attention_weights["dynamic_wearable"]


# -----------------------------------------------------------------------------
# 2. Longitudinal Forecasting Tests
# -----------------------------------------------------------------------------
def test_longitudinal_forecaster_survival_and_horizon():
    forecaster = LongitudinalForecaster()

    # Test Next-Menses Forecast
    menses_forecast = forecaster.forecast_next_menses(
        current_cycle_day=20.0,
        historical_cycle_mean=35.0,
        historical_cycle_std=4.0,
        skin_temp=35.9,  # Active luteal shift
    )

    assert isinstance(menses_forecast, NextMensesForecast)
    assert menses_forecast.ovulation_detected_this_cycle is True
    assert menses_forecast.predicted_arrival_day > 20.0
    assert len(menses_forecast.daily_probability_density) > 0

    # Test 6-Month Complication Progression Horizon
    profile = {"cycle_day": 18, "cycle_length": 45, "glucose": 118.0, "bmi": 29.0}
    telemetry = {"rmssd": 24.0, "skin_temp": 35.3}

    horizon = forecaster.evaluate_longitudinal_horizon(profile, telemetry, adherence_score=0.90)

    assert len(horizon.timeline_months) == 7
    # Active intervention fasting glucose must decrease over 6 months
    assert horizon.six_month_glycemic_trajectory["active_intervention"][-1] < horizon.six_month_glycemic_trajectory["active_intervention"][0]
    # Status quo must worsen or stay high
    assert horizon.six_month_glycemic_trajectory["status_quo"][-1] > horizon.six_month_glycemic_trajectory["active_intervention"][-1]
    # Ovulatory recovery probability must increase over time
    assert horizon.ovulatory_resumption_probabilities["180_days"] > horizon.ovulatory_resumption_probabilities["30_days"]


# -----------------------------------------------------------------------------
# 3. Biology-Informed Hormonal Neural ODE Tests
# -----------------------------------------------------------------------------
def test_hormonal_neural_ode_simulation():
    ode_engine = HormonalNeuralODE(step_size_days=0.5)

    # Simulate an insulin-resistant patient (expected follicular arrest)
    pcos_sim = ode_engine.simulate_30_days(
        fasting_glucose=115.0,
        fasting_insulin=24.0,
        resting_hr=82.0,
        stress_score=45.0,
        bmi=29.5,
        in_remission_treatment=False,
    )

    assert isinstance(pcos_sim, HormonalSimulationResult)
    assert len(pcos_sim.days) == 31
    assert pcos_sim.mean_lh_fsh_ratio >= 1.5
    assert pcos_sim.theca_hyperplasia_index > 40.0
    assert len(pcos_sim.lh_concentration) == 31

    # Simulate the same patient under active remission treatment
    remission_sim = ode_engine.simulate_30_days(
        fasting_glucose=92.0,
        fasting_insulin=8.5,
        resting_hr=68.0,
        stress_score=15.0,
        bmi=24.5,
        in_remission_treatment=True,
    )

    # Treatment should lower theca hyperplasia and improve follicular kinetics
    assert remission_sim.theca_hyperplasia_index < pcos_sim.theca_hyperplasia_index
    assert remission_sim.mean_lh_fsh_ratio < pcos_sim.mean_lh_fsh_ratio


# -----------------------------------------------------------------------------
# 4. Synthetic Cohort Generator Tests
# -----------------------------------------------------------------------------
def test_synthetic_cohort_generator():
    generator = SyntheticCohortGenerator(random_seed=123)

    # Generate small test cohort (15 samples per phenotype)
    df, metrics = generator.generate_cohort(samples_per_phenotype=15)

    assert len(df) == 15 * 7  # 7 subpopulations
    assert "PCOS (Y/N)" in df.columns
    assert "BMI" in df.columns
    assert "LH:FSH" in df.columns
    assert "AMH(ng/mL)" in df.columns

    # Verify distributions are plausible
    assert df["Age (yrs)"].min() >= 16.0
    assert df["Age (yrs)"].max() <= 50.0
    assert df["BMI"].min() >= 16.0

    # Lean PCOS should have significantly lower BMI than Metabolic PCOS
    lean_bmi = df[df["subpopulation"] == "lean_pcod"]["BMI"].mean()
    metabolic_bmi = df[df["subpopulation"] == "metabolic_pcod"]["BMI"].mean()
    assert lean_bmi < 24.0
    assert metabolic_bmi > 29.0
    assert metrics.privacy_disclosure_risk_pct < 5.0


# -----------------------------------------------------------------------------
# 5. Counterfactual Recourse (XAI 2.0) Tests
# -----------------------------------------------------------------------------
def test_counterfactual_recourse_engine():
    engine = CounterfactualRecourseEngine()

    high_risk_state = {
        "glucose": 124.0,
        "bmi": 29.4,
        "rmssd": 22.0,
        "lux": 65.0,
        "sleep_hours": 5.8,
        "pulse": 84.0,
    }

    result = engine.optimize_recourse(high_risk_state, target_remission_pct=75.0)

    assert result.initial_risk_pct > 60.0
    assert result.projected_post_recourse_risk_pct < result.initial_risk_pct
    assert len(result.quickest_win_pathway) > 0
    assert len(result.structural_remission_pathway) > 0

    # Test interactive What-If simulation
    what_if = engine.simulate_what_if(
        high_risk_state,
        adjustments={"glucose": 92.0, "bmi": 24.0, "lux": 10.0, "rmssd": 45.0},
    )
    assert what_if["new_projected_risk_pct"] < result.initial_risk_pct
    assert what_if["risk_delta_pct"] < 0.0


# -----------------------------------------------------------------------------
# 6. Bayesian Personal Twin Calibrator Tests
# -----------------------------------------------------------------------------
def test_bayesian_personal_calibrator():
    # Test athlete demographic prior
    athlete_calibrator = BayesianPersonalTwinCalibrator(demographic_profile={"is_athlete": True})
    assert athlete_calibrator.posteriors["heart_rate"].mu == 52.0

    # Test standard population prior
    std_calibrator = BayesianPersonalTwinCalibrator()
    assert std_calibrator.posteriors["heart_rate"].mu == 72.0

    # Feed 30 continuous resting heart rate observations (~65 bpm)
    for hr_val in np.random.normal(65.0, 3.0, 30):
        state = std_calibrator.update_observation("heart_rate", float(hr_val))

    assert state.is_calibrated is True
    assert 60.0 <= state.posterior_mean <= 70.0
    assert state.credible_interval_95[0] < state.posterior_mean < state.credible_interval_95[1]

    # Evaluate personal Z-score
    z_score, is_anomaly = std_calibrator.evaluate_personal_zscore("heart_rate", 65.0)
    assert abs(z_score) < 1.5
    assert is_anomaly is False

    z_extreme, is_extreme = std_calibrator.evaluate_personal_zscore("heart_rate", 98.0)
    assert abs(z_extreme) > 3.0
    assert is_extreme is True


# -----------------------------------------------------------------------------
# 7. Lab Report OCR Parser & Smart Imputer Tests
# -----------------------------------------------------------------------------
def test_lab_report_ocr_parser():
    parser = LabReportOCRParser()

    sample_report = """
    DR LAL PATHLABS — CLINICAL BIOCHEMISTRY REPORT
    Patient Name: Ananya Sharma | UHID: DLPL-99281 | Date: 12/10/2026
    --------------------------------------------------
    TEST DESCRIPTION                   VALUE       UNITS
    Fasting Blood Sugar (FBS)          112.5       mg/dL
    Serum Insulin (Fasting)            22.4        uIU/mL
    HbA1c Glycated Hemoglobin          5.9         %
    Luteinizing Hormone (LH)           15.8        mIU/mL
    Follicle Stimulating Hormone (FSH) 5.2         mIU/mL
    Anti-Mullerian Hormone (AMH)       6.4         ng/mL
    Serum Triglycerides                185.0       mg/dL
    HDL Cholesterol                    38.0        mg/dL
    Total Testosterone                 68.0        ng/dL
    --------------------------------------------------
    """

    parsed = parser.parse_report_text(sample_report)

    assert parsed.patient_id == "DLPL-99281"
    assert parsed.lab_name == "Lal Pathlabs"
    assert parsed.raw_biomarkers["fasting_glucose"] == 112.5
    assert parsed.raw_biomarkers["fasting_insulin"] == 22.4
    assert parsed.raw_biomarkers["lh"] == 15.8
    assert parsed.raw_biomarkers["fsh"] == 5.2

    # Derived Indices Verification:
    # HOMA-IR = (112.5 * 22.4) / 405 = 6.22
    assert "homa_ir" in parsed.derived_indices
    assert parsed.derived_indices["homa_ir"] > 5.0
    # LH:FSH = 15.8 / 5.2 = 3.04
    assert parsed.derived_indices["lh_fsh_ratio"] > 2.5
    # Trig/HDL = 185 / 38 = 4.87
    assert parsed.derived_indices["triglyceride_to_hdl_ratio"] > 4.0

    # Clinical flags must identify insulin resistance and LH:FSH elevation
    assert any("HOMA-IR" in f for f in parsed.clinical_flags)
    assert any("LH:FSH" in f for f in parsed.clinical_flags)

    # Imputed full vector must contain all required inference fields
    assert "fasting_glucose" in parsed.imputed_full_vector
    assert "homa_ir" in parsed.imputed_full_vector
    assert parsed.completeness_score_pct > 50.0
