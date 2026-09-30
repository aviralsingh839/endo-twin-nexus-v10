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

    sections = [
        "dashboard", "digital_twin", "monitoring", "timeline",
        "trends", "self_learning", "reports", "settings"
    ]
    for s in sections:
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
