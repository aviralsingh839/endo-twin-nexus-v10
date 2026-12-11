import os
import pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtW = pytest.importorskip("PySide6.QtWidgets")
from extensions.ui.patient_panel import ABSTAIN_TEXT, attach_patient_tabs, build_panel


@pytest.fixture(scope="module")
def app():
    return QtW.QApplication.instance() or QtW.QApplication([])


def test_attach_adds_tab(app):
    t = QtW.QTabWidget()
    attach_patient_tabs(t)
    assert t.count() == 1 and t.tabText(0) == "Research Extensions"


def test_panel_text_safe_and_abstains(app):
    panel = build_panel()
    texts = " ".join(l.text() for l in panel.findChildren(QtW.QLabel)).lower()
    assert "insufficient data" in texts and "normal" not in texts
    for bad in ("diagnosis", "core temperature", "dose recommendation"):
        assert bad not in texts
