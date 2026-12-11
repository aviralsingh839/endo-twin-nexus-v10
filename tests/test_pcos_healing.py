"""Tests for Honest PCOD Longitudinal Remission Tracking & Multi-System Complication Engine (V12.0)."""
from __future__ import annotations

import pytest
from src.disease_modules.pcos_healing import (
    HealingTrajectoryResult,
    PCODComplicationsAndHealingEngine,
)


def test_pcod_healing_engine_healthy_baseline_single_visit():
    """Single visit must return INSUFFICIENT_HISTORY_BASELINE_ONLY and zero fabricated projections."""
    engine = PCODComplicationsAndHealingEngine()
    profile = {
        "has_pcod": False,
        "bmi": 21.5,
        "fasting_glucose": 88.0,
        "fasting_insulin_uIU_ml": 6.5,
        "systolic_bp": 115.0,
        "diastolic_bp": 74.0,
        "usual_cycle_length_days": 28.0,
        "days_since_last_period": 14.0,
        "cycle_irregular": False,
        "snoring": False,
        "daytime_tiredness": False,
        "observed_apnea": False,
    }
    telemetry = {
        "hr_bpm": 65.0,
        "rmssd_ms": 52.0,
        "skin_temp_c": 36.2,
        "gsr_tonic": 0.22,
        "lux": 8.0,
        "room_temp_c": 20.5,
        "humidity_pct": 48.0,
        "pressure_hpa": 1014.0,
    }

    res = engine.evaluate_complications_and_healing(profile=profile, telemetry=telemetry)
    assert isinstance(res, HealingTrajectoryResult)
    assert res.has_pcod is False
    assert res.trend_status == "INSUFFICIENT_HISTORY_BASELINE_ONLY"
    assert res.remission_score_pct is not None and res.remission_score_pct >= 75.0
    assert len(res.complication_domains) == 6
    assert res.complication_burden_pct is not None and res.complication_burden_pct < 35.0
    # Zero fabricated slopes or 30/60/90-day healing forecasts on single visit!
    assert res.trajectory_slope_pct_per_month is None
    assert res.projected_30d_score is None
    assert res.projected_60d_score is None
    assert res.projected_90d_score is None


def test_pcod_healing_engine_elevated_risk_profile():
    """Verify ACOG >=90d endometrial safety alert, ADA 2024 glycemic HIGH tier, and STOP-BANG."""
    engine = PCODComplicationsAndHealingEngine()
    profile = {
        "has_pcod": True,
        "bmi": 32.4,
        "fasting_glucose": 128.0,
        "fasting_insulin_uIU_ml": 22.0,
        "systolic_bp": 142.0,
        "diastolic_bp": 90.0,
        "usual_cycle_length_days": 55.0,
        "days_since_last_period": 95.0,
        "cycle_irregular": True,
        "hirsutism": True,
        "snoring": True,
        "daytime_tiredness": True,
        "observed_apnea": True,
    }
    telemetry = {
        "hr_bpm": 88.0,
        "rmssd_ms": 19.0,
        "skin_temp_c": 34.0,
        "gsr_tonic": 0.85,
        "lux": 85.0,
        "room_temp_c": 25.5,
    }

    res = engine.evaluate_complications_and_healing(profile=profile, telemetry=telemetry)
    assert res.has_pcod is True
    # Endometrial domain must be high urgency due to amenorrhea >= 90 days (ACOG / 2023 Guideline)
    endo_dom = next(d for d in res.complication_domains if "Endometrial" in d.name)
    assert endo_dom.risk_level == "HIGH"
    assert endo_dom.urgency_tier == "Immediate Medical Evaluation"

    # Glycemic domain must detect ADA diabetes threshold & true HOMA-IR
    gly_dom = next(d for d in res.complication_domains if "Glycemic" in d.name)
    assert gly_dom.risk_level == "HIGH"
    assert "homa_ir" in gly_dom.biomarkers

    # Sleep apnea domain evaluated via STOP-BANG (not fake SpO2)
    osa_dom = next(d for d in res.complication_domains if "Sleep Apnea" in d.name)
    assert osa_dom.risk_level in ("MODERATE", "HIGH")
    assert osa_dom.biomarkers["stop_bang_score"] >= 3

    assert res.remission_score_pct is not None and res.remission_score_pct < 50.0
    assert len(res.priority_interventions) >= 2


def test_pcod_healing_trajectory_to_dict_and_missing_data_honesty():
    """Verify blank profile outputs CLINICAL_DATA_NEEDED with zero fabricated scores."""
    engine = PCODComplicationsAndHealingEngine()
    res = engine.evaluate_complications_and_healing()
    d = res.to_dict()
    assert d["trend_status"] == "INSUFFICIENT_HISTORY_BASELINE_ONLY"
    assert d["projected_30d_score"] is None
    assert d["projected_60d_score"] is None
    assert d["projected_90d_score"] is None
    assert "complication_domains" in d
    assert "environmental_circadian_context" in d
    assert all(dom["risk_level"] == "CLINICAL_DATA_NEEDED" for dom in d["complication_domains"])
    assert all(dom["risk_score_pct"] is None for dom in d["complication_domains"])
