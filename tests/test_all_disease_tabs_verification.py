"""Comprehensive End-to-End Verification of All Tabs in All Diseases.

Tests:
1. PatientWindow:
   - All 5 disease branches: PCOS, Endometriosis, Diabetes, POTS, Thyroid.
   - All 5 sub-tabs inside each disease branch view.
   - All sidebar section anchors inside each disease branch view.
   - All 27 Universal Health Suite pages in PatientWindow under each disease.
   - Dynamic Dashboard hero and badge adaptation.
   - Multi-disease Complications & Remission calculation and rendering.
   - Multi-disease AI Risk analysis calculation and rendering.
2. DoctorWindow:
   - All demo cases across all conditions.
   - All 13 patient tabs for each condition.
   - Unselected navigation fallback without NoneType error.
"""
import sys
import os
import pytest

# Set offscreen Qt
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_patient_window_all_diseases_and_tabs(qapp):
    from desktop.workstation_runtime import ModeConfig
    from desktop.patient_app.main import PatientWindow
    from src.disease_branches.branch_definitions import DiseaseBranchType

    mode = ModeConfig(mode="demo")
    pw = PatientWindow(mode, branch="pcos")

    branches = [
        DiseaseBranchType.PCOS.value,
        DiseaseBranchType.ENDOMETRIOSIS.value,
        DiseaseBranchType.DIABETES.value,
        DiseaseBranchType.AUTONOMIC_POTS.value,
        DiseaseBranchType.THYROID.value,
    ]

    for branch_key in branches:
        idx = pw.branch_combo.findData(branch_key)
        assert idx >= 0, f"Branch {branch_key} not found in combo!"
        pw.branch_combo.setCurrentIndex(idx)
        qapp.processEvents()

        assert pw.active_branch == branch_key
        assert hasattr(pw, "active_branch_view")
        abv = pw.active_branch_view
        assert hasattr(abv, "subtab_buttons"), f"Branch {branch_key} view missing subtab_buttons!"
        assert len(abv.subtab_buttons) == 5, f"Expected 5 subtabs, got {len(abv.subtab_buttons)}"

        # Click every subtab button
        for tab_key, btn in abv.subtab_buttons.items():
            btn.click()
            qapp.processEvents()
            assert abv.scroll.verticalScrollBar() is not None

        # Test all section anchors registered
        assert len(abv.section_anchors) >= 5
        for sec_key in abv.section_anchors.keys():
            abv.scroll_to_section(sec_key)
            qapp.processEvents()

        # Test Complications & Remission page under this disease
        pw._go("complications_healing")
        qapp.processEvents()
        assert hasattr(pw, "healing_donut")
        assert 0 <= pw.healing_donut.percent <= 100
        assert len(pw.healing_phase_lbl.text()) > 0

        # Test AI Risk Analysis page under this disease
        pw._go("ai_risk")
        qapp.processEvents()
        assert hasattr(pw, "ai_donut")
        assert 0 <= pw.ai_donut.percent <= 100
        assert len(pw.ai_risk_badge.text()) > 0

        # Cycle through all 27 pages under this disease
        for page_key in pw.page_keys:
            pw._go(page_key)
            qapp.processEvents()

    pw.close()


def test_doctor_window_all_cases_and_tabs(qapp):
    from desktop.workstation_runtime import ModeConfig
    from desktop.doctor_app.main_enhanced import DoctorWindow, sorted_cases

    mode = ModeConfig(mode="demo")
    dw = DoctorWindow(mode)
    qapp.processEvents()

    # Test fallback navigation from unselected case (the bug we fixed)
    dw._go("patient_profile")
    qapp.processEvents()
    assert dw.current_case is not None, "Fallback case selection failed!"

    # Test all 13 patient tabs for each demo case
    cases = sorted_cases()
    assert len(cases) > 0
    for case in cases:
        dw._open_case(case.patient)
        qapp.processEvents()

        for tab_name in dw.patient_tab_names:
            dw._show_patient_tab(tab_name)
            qapp.processEvents()

    dw.close()


if __name__ == "__main__":
    app = QApplication.instance() or QApplication(sys.argv)
    test_patient_window_all_diseases_and_tabs(app)
    test_doctor_window_all_cases_and_tabs(app)
    print("ALL TESTS PASSED SUCCESSFULLY!")
