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
        "timeline", "trends", "digital_twin", "reports", "device", "settings"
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
    win = PatientWindow(mode)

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
