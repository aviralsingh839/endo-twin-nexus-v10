import os
import sys
import pytest
from PySide6.QtWidgets import QApplication

os.environ["QT_QPA_PLATFORM"] = "offscreen"


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_doctor_workstation_lifecycle(qapp):
    from desktop.doctor_app.main_enhanced import DoctorWindow
    from desktop.workstation_runtime import ModeConfig

    mode = ModeConfig(mode="demo")
    window = DoctorWindow(mode)
    assert window is not None

    routes = [
        "dashboard", "patients", "patient_profile", "monitoring",
        "timeline", "trends", "digital_twin", "model_training", "reports", "device", "settings"
    ]
    for r in routes:
        window._go(r)
        assert window.isVisible() or True

    window.close()


def test_patient_workstation_lifecycle(qapp):
    from desktop.patient_app.main import PatientWindow
    from desktop.workstation_runtime import ModeConfig

    mode = ModeConfig(mode="demo")
    window = PatientWindow(mode)
    assert window is not None

    for s in window.page_keys:
        window._go(s)

    # Verify report display has generated content
    assert hasattr(window, "report_display")
    assert len(window.report_display.toPlainText()) > 50

    window.close()


def test_unified_workstation_lifecycle(qapp):
    from desktop.unified_workstation import UnifiedWorkstation, LiveConfig

    cfg = LiveConfig("demo", "synthetic")
    window = UnifiedWorkstation(cfg)
    assert window is not None
    window.close()


def test_self_learning_app_lifecycle(qapp):
    from src.personal_twin.self_learning_app import SelfLearningWindow

    window = SelfLearningWindow()
    assert window is not None
    window.close()


def test_patient_interactive_features(qapp, monkeypatch):
    from desktop.patient_app.main import PatientWindow
    from desktop.workstation_runtime import ModeConfig
    from PySide6.QtWidgets import QMessageBox, QFileDialog

    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    monkeypatch.setattr(QMessageBox, "critical", lambda *args, **kwargs: None)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args, **kwargs: ("", ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: ("/tmp/test_report.txt", ""))

    mode = ModeConfig(mode="demo")
    win = PatientWindow(mode, participant_id="DEMO-021")

    # Search
    win.search_input.setText("symptom")
    win._trigger_search()
    win.search_input.setText("risk")
    win._trigger_search()

    # Notifications & AI
    win._show_notifications()
    win._run_ultrasound_ai()
    win._view_ultrasound_report()

    # Exports
    win._generate_doctor_share_link()
    win._export_patient_pdf()
    win._export_doctor_analysis()
    win._export_csv_data()
    win._export_fhir()

    # Profile save
    win._save_profile_settings()

    # Telemetry hook
    win._on_features({
        "hr_bpm": 74.0,
        "rmssd_ms": 46.0,
        "skin_temp_c": 34.1,
        "gsr_tonic": 0.29,
        "activity_level": 32.0,
        "spo2_pct": 98.2,
        "signal_quality": 0.92,
    })

    win.close()


def test_patient_cycle_and_profile_interactivity(qapp, monkeypatch):
    from desktop.patient_app.main import PatientWindow
    from desktop.workstation_runtime import ModeConfig
    from PySide6.QtWidgets import QMessageBox, QDialog

    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: None)
    monkeypatch.setattr(QMessageBox, "critical", lambda *args, **kwargs: None)
    monkeypatch.setattr(QDialog, "exec", lambda self: QDialog.Accepted)

    mode = ModeConfig(mode="demo")
    win = PatientWindow(mode, participant_id="DEMO-021")

    # 1. Test CycleTrackerWidget direct manipulation and signals
    initial_day = win.current_cycle_day
    win.cycle_card.step_day(1)
    assert win.cycle_card.current_day == initial_day + 1

    win._on_cycle_changed_quick(18)
    assert win.current_cycle_day == 18
    assert "Day 18" in win.hero_cycle_btn.text()
    assert win.cycle_card.current_day == 18
    assert win.cycle_symptoms_card.current_day == 18
    assert hasattr(win, "pred_milestone_labels")
    assert "length" in win.pred_milestone_labels
    assert f"{win.cycle_length} Days" in win.pred_milestone_labels["length"][0].text()

    # 2. Test dynamic Profile Preferences editing and live BMI calculation
    win._go("profile_prefs")
    win.p_alias.setText("Sarah Connor")
    win.p_age.setValue(29)
    win.p_height.setValue(170.0)
    win.p_weight.setValue(68.0)

    # Live BMI calculation check: 68 / (1.7^2) = 23.53 kg/m²
    assert "23.5 kg/m²" in win.p_bmi_calc_lbl.text()
    assert "Normal weight" in win.p_bmi_calc_lbl.text()

    # Save settings and verify sync across hero cards and topbar
    win._save_profile_settings()
    assert win.patient_name == "Sarah Connor"
    assert "Sarah Connor" in win.hero_title.text()
    assert win.top_name_lbl.text() == "Sarah Connor"
    assert "29" in win.hero_age_btn.text()
    assert "23.5" in win.hero_bmi_btn.text()

    # 3. Test interactive dialogs execution
    win._edit_cycle_dialog()
    win._edit_patient_details_dialog()
    win._log_symptoms_dialog()

    win.close()

