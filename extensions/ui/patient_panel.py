"""Read-only 'Research Extensions' tab for PatientWindow (ENDO_EXT=1 only).

Abstention is shown as 'insufficient data' — never 'normal' or 'reassure'.
"""
import importlib

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from extensions.core import assert_safe_wording

MODULES = ("nexttest_voi", "therapytwin", "thermograd")
ABSTAIN_TEXT = "Insufficient data — no result shown. Keep wearing the device or ask your clinician."


def _module_card(name: str) -> QLabel:
    try:
        mod = importlib.import_module(f"extensions.{name}")
        summary = (mod.__doc__ or name).strip().splitlines()[0]
    except Exception as exc:  # module failure must never break the app
        summary = f"unavailable ({type(exc).__name__})"
    text = f"<b>{name}</b> (research only)<br>{summary}<br><i>{ABSTAIN_TEXT}</i>"
    assert_safe_wording(text)
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    return lbl


def build_panel() -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.addWidget(QLabel("<h3>Research Extensions</h3>Experimental, not a medical result."))
    for name in MODULES:
        lay.addWidget(_module_card(name))
    lay.addStretch(1)
    return w


def attach_patient_tabs(tab_widget) -> None:
    try:
        tab_widget.addTab(build_panel(), "Research Extensions")
    except Exception:
        pass  # extensions must never break the existing UI
