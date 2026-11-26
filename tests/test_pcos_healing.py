"""Tests for PCOD Complications and Healing / Remission Trajectory Engine."""
import pytest
from src.disease_modules.pcos_healing import PCODComplicationsAndHealingEngine, HealingTrajectoryResult


def test_pcod_healing_engine_healthy_profile():
    engine = PCODComplicationsAndHealingEngine()
    profile = {
        "has_pcod": False,
        "bmi": 21.5,
        "glucose_mg_dl": 88.0,
        "systolic_bp": 115.0,
        "diastolic_bp": 74.0,
        "usual_cycle_length_days": 28.0,
        "days_since_last_period": 14.0,
        "cycle_irregular": False,
    }
    telemetry = {
        "hr_bpm": 65.0,
        "rmssd_ms": 52.0,
        "skin_temp_c": 36.2,
        "gsr_tonic": 0.22,
        "spo2_pct": 98.5,
        "lux": 8.0,
        "room_temp_c": 20.5,
        "humidity_pct": 48.0,
        "pressure_hpa": 1014.0,
    }

    res = engine.evaluate_complications_and_healing(profile=profile, telemetry=telemetry)
    assert isinstance(res, HealingTrajectoryResult)
    assert res.has_pcod is False
    assert res.remission_score_pct >= 75.0
    assert "Phase 3" in res.remission_phase or "Phase 4" in res.remission_phase
    assert len(res.complication_domains) == 6
    assert res.complication_burden_pct < 35.0
    assert res.projected_90d_score >= res.remission_score_pct


def test_pcod_healing_engine_elevated_risk_profile():
    engine = PCODComplicationsAndHealingEngine()
    profile = {
        "has_pcod": True,
        "bmi": 32.4,
        "glucose_mg_dl": 128.0,
        "systolic_bp": 138.0,
        "diastolic_bp": 88.0,
        "usual_cycle_length_days": 55.0,
        "days_since_last_period": 95.0,
        "cycle_irregular": True,
        "hirsutism": True,
    }
    telemetry = {
        "hr_bpm": 88.0,
        "rmssd_ms": 19.0,
        "skin_temp_c": 34.0,
        "gsr_tonic": 0.85,
        "spo2_pct": 93.8,
        "lux": 85.0,
        "room_temp_c": 25.5,
    }

    res = engine.evaluate_complications_and_healing(profile=profile, telemetry=telemetry)
    assert res.has_pcod is True
    # Endometrial domain must be high urgency due to amenorrhea >90 days
    endo_dom = next(d for d in res.complication_domains if "Endometrial" in d.name)
    assert endo_dom.risk_level in ("HIGH", "ELEVATED")
    assert endo_dom.urgency_tier == "Immediate Medical Evaluation"

    # Glycemic domain must detect elevated diabetes threshold
    gly_dom = next(d for d in res.complication_domains if "Glycemic" in d.name)
    assert gly_dom.risk_level == "HIGH"

    # Remission phase should indicate acute dysregulation
    assert "Phase 0" in res.remission_phase or "Phase 1" in res.remission_phase
    assert res.remission_score_pct < 50.0
    assert len(res.priority_interventions) >= 2


def test_pcod_healing_trajectory_to_dict():
    engine = PCODComplicationsAndHealingEngine()
    res = engine.evaluate_complications_and_healing()
    d = res.to_dict()
    assert "remission_score_pct" in d
    assert "complication_domains" in d
    assert "projected_30d_score" in d
    assert "projected_60d_score" in d
    assert "projected_90d_score" in d
    assert "environmental_circadian_context" in d
