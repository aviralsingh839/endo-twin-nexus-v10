"""Unit and integration tests for Doctor Workstation and 10-Minute Wear Diagnostic Hub."""
import os
import pytest
from PySide6.QtWidgets import QApplication

# Ensure headless Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_ten_minute_wear_diagnostic_widget_creation(qapp):
    from desktop.doctor_app.ten_minute_wear_diagnostic import TenMinuteWearDiagnosticWidget
    widget = TenMinuteWearDiagnosticWidget()
    assert widget is not None
    assert widget.target_s == 600.0
    assert widget.elapsed_s == 0.0
    assert not widget.is_running


def test_ten_minute_wear_simulation_and_prediction(qapp):
    from desktop.doctor_app.ten_minute_wear_diagnostic import TenMinuteWearDiagnosticWidget
    widget = TenMinuteWearDiagnosticWidget()

    # Test with PCOS Patient
    pcos_profile = {
        "participant_id": "PT-TEST-001",
        "patient_name": "Test PCOS Patient",
        "has_pcod": True,
        "cycle_irregular": True,
        "usual_cycle_length_days": 38.0,
        "resting_hr_bpm": 85.0,
        "hrv_rmssd_ms": 22.0,
        "skin_temp_c": 33.6,
        "branch_id": "pcos",
    }
    widget.set_patient_profile(pcos_profile)
    widget.simulate_10min_wear()

    assert len(widget.records) == 601
    assert widget.elapsed_s == 600.0
    assert "LIKELY PCOD" in widget.pcos_status_pill.text()
    assert "%" in widget.pcos_prob_label.text()
    assert int(widget.pcos_prob_label.text().replace("%", "")) >= 50

    # Test with Healthy Normal Profile
    normal_profile = {
        "participant_id": "PT-TEST-002",
        "patient_name": "Test Healthy Patient",
        "has_pcod": False,
        "cycle_irregular": False,
        "usual_cycle_length_days": 28.0,
        "resting_hr_bpm": 68.0,
        "hrv_rmssd_ms": 52.0,
        "skin_temp_c": 34.4,
        "branch_id": "general",
    }
    widget.set_patient_profile(normal_profile)
    widget.simulate_10min_wear()

    assert "LOW RISK" in widget.pcos_status_pill.text()
    assert int(widget.pcos_prob_label.text().replace("%", "")) < 50


def test_doctor_window_startup_and_pages(qapp):
    from desktop.doctor_app.main_enhanced import DoctorWindow
    from desktop.workstation_runtime import ModeConfig

    window = DoctorWindow(ModeConfig(mode="demo"))
    assert window is not None
    assert "wear_diagnostic" in window.page_keys
    assert "clinical_twins" in window.page_keys

    # Navigate all primary de-clustered workspaces
    for key in window.page_keys:
        window._go(key)
        assert window.stack.currentWidget() is not None

    # Verify active patient is auto-selected
    profile = window._profile()
    assert profile is not None
    assert profile.get("patient") or profile.get("alias")

    # Verify 1-click stream mode toggle
    initial_mode = window.mode.mode
    window._toggle_data_mode()
    assert window.mode.mode != initial_mode
    window._toggle_data_mode()
    assert window.mode.mode == initial_mode

    # Clean shutdown
    window.session.stop()
    window.bridge.stop()
    window.close()
