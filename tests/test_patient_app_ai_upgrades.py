"""Test suite for V9.5 AI Model Upgrade UI Cards embedded in Patient Workstation."""
import os
import sys
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication, QMessageBox
from desktop.patient_app.main import PatientWindow
from desktop.workstation_runtime import ModeConfig


@pytest.fixture(scope="module")
def qt_app():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def patient_window(qt_app, monkeypatch):
    # Mock modal dialogs so non-interactive tests run cleanly
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: None)
    win = PatientWindow(mode=ModeConfig("demo"), participant_id="DEMO-021")
    yield win
    win.close()


def test_ai_cards_instantiation(patient_window):
    """Verify all 7 AI upgrade cards are initialized on the PatientWindow."""
    assert hasattr(patient_window, "card_multimodal"), "Missing card_multimodal"
    assert hasattr(patient_window, "card_synthetic"), "Missing card_synthetic"
    assert hasattr(patient_window, "card_hormonal_ode"), "Missing card_hormonal_ode"
    assert hasattr(patient_window, "card_bayesian"), "Missing card_bayesian"
    assert hasattr(patient_window, "card_longitudinal"), "Missing card_longitudinal"
    assert hasattr(patient_window, "card_recourse"), "Missing card_recourse"
    assert hasattr(patient_window, "card_lab_ocr"), "Missing card_lab_ocr"


def test_multimodal_ai_card_execution(patient_window):
    """Test interactive execution of Multimodal Cross-Attention Deep Fusion Network."""
    patient_window._run_multimodal_assessment()
    text = patient_window.card_multimodal.narrative_lbl.text()
    assert text != "", "Narrative label should not be empty after multimodal inference"
    assert patient_window.card_multimodal.bar_clinical[0].value() > 0


def test_synthetic_cohort_card_execution(patient_window):
    """Test synthetic cohort generation and benchmarking against patient metrics."""
    patient_window.card_synthetic.populate_comparison(patient_window.profile)
    table = patient_window.card_synthetic.table
    assert table.rowCount() == 6
    assert "BMI" in table.item(0, 0).text()


def test_hormonal_neural_ode_card_execution(patient_window):
    """Test 30-day HPO axis simulation using Runge-Kutta 4th Order numerical solver."""
    patient_window._run_hormonal_ode_sim()
    table = patient_window.card_hormonal_ode.table
    assert table.rowCount() == 5
    assert "Day 0.0" in table.item(0, 0).text() or "Day" in table.item(0, 0).text()


def test_bayesian_online_calibration_card(patient_window):
    """Test continual Normal-Inverse-Gamma conjugate updating from telemetry."""
    patient_window._run_bayesian_telemetry_ingest()
    table = patient_window.card_bayesian.table
    assert table.rowCount() == 4
    # Switch preset
    patient_window._change_bayesian_prior_preset(1)
    assert table.rowCount() == 4


def test_longitudinal_survival_forecaster_card(patient_window):
    """Test next-menses survival arrival density and 6-month complication horizon."""
    patient_window._run_longitudinal_forecast()
    traj_table = patient_window.card_longitudinal.traj_table
    assert traj_table.rowCount() == 3
    assert "Glycemic" in traj_table.item(0, 0).text()


def test_counterfactual_recourse_card(patient_window):
    """Test actionable Explainable AI 2.0 dual-pathway recourse optimization."""
    patient_window._run_counterfactual_recourse()
    table = patient_window.card_recourse.table
    assert table.rowCount() > 0
    assert patient_window.card_recourse.b_post.findChild(type(patient_window.card_recourse.summary_lbl), "val").text() != "--"


def test_lab_report_ocr_card(patient_window, monkeypatch):
    """Test blood report OCR extraction, derived index calculation, and profile saving."""
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    import desktop.patient_app.main as pam
    import src.personal_twin.profile_store as ps
    monkeypatch.setattr(pam, "save_profile", lambda *args, **kwargs: None)
    monkeypatch.setattr(ps, "save_profile", lambda *args, **kwargs: None)

    ocr_card = patient_window.card_lab_ocr
    ocr_card._load_sample_report()
    assert ocr_card.table.rowCount() >= 8
    assert ocr_card.last_parsed_report is not None
    assert "homa_ir" in ocr_card.last_parsed_report.derived_indices

    # Save to profile
    ocr_card._save_to_profile()
    assert patient_window.profile.get("fasting_glucose") == 118.0
