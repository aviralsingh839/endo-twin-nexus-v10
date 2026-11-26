"""Shared ENDO-TWIN NEXUS clinical workstation visual language.

Matches the pixel-exact Swiss medical design system in:
- docs/ui_references/UI_REFERENCE_INDEX.md
- docs/ui_references/00_brand_logo_and_icons.png
"""
from typing import Dict, Union

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QHBoxLayout


def qss_tint(hex_color: str, alpha_pct: Union[int, float]) -> str:
    """Return a CSS ``rgba()`` color for stylesheets.

    Qt stylesheets mis-parse 8-digit hex (``#AARRGGBB``, alpha first), so
    translucent brand tints must be expressed as ``rgba(r, g, b, N%)``.
    """
    c = QColor(hex_color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {alpha_pct}%)"


# ---------------------------------------------------------------------------
# Clean Clinical Light Theme (DEFAULT across Patient & Self-Learning)
# ---------------------------------------------------------------------------
LIGHT_APP_QSS = """
QMainWindow,QWidget{
    background:#F8FAFC;color:#0F172A;
    font-family:"Inter","Noto Sans","Segoe UI",sans-serif;font-size:12px;
}
QFrame#sidebar{
    background:#FFFFFF;
    border-right:1px solid #E2E8F0;
}
QFrame#topbar{
    background:#FFFFFF;
    border-bottom:1px solid #E2E8F0;
}
QFrame#patientHeader{
    background:#FFFFFF;
    border:1px solid #5EEAD4;border-radius:12px;
}
QFrame#card,QFrame#vitalCard{
    background:#FFFFFF;
    border:1px solid #E2E8F0;border-radius:12px;
}
QFrame#soft{
    background:#F1F5F9;
    border:1px solid #E2E8F0;border-radius:10px;
}
QFrame#hero{
    background:#F0FDFA;
    border:1px solid #5EEAD4;border-radius:12px;
}
QLabel{background:transparent;}
QLabel#brand{color:#0F172A;font-size:17px;font-weight:900;}
QLabel#eyebrow{color:#0F766E;font-size:9px;font-weight:800;letter-spacing:0.9px;}
QLabel#title{color:#0F172A;font-size:22px;font-weight:900;}
QLabel#subtitle{color:#475569;font-size:12px;font-weight:600;}
QLabel#muted{color:#64748B;font-size:10px;}
QLabel#metricValue{color:#0F172A;font-size:22px;font-weight:800;}
QLabel#bigValue{color:#0F172A;font-size:30px;font-weight:900;}
QLabel#sectionTitle{color:#0F172A;font-size:14px;font-weight:800;}
QLabel#smallCaps{color:#64748B;font-size:9px;font-weight:800;letter-spacing:0.8px;}
QLabel#dashboardWelcome{color:#0F172A;font-size:20px;font-weight:900;}
QLabel#dashboardDate{color:#64748B;font-size:11px;}
QLabel#dashboardClock{color:#0D9488;font-size:14px;font-weight:800;}
QLabel#brandAccent{color:#0D9488;font-size:16px;font-weight:900;}
QLabel#liveSignal{color:#059669;font-weight:800;font-size:10px;}
QLabel#signalName{color:#475569;font-weight:700;font-size:10px;}
QLabel#signalValue{color:#0F172A;font-weight:800;font-size:11px;}
QPushButton#nav{
    text-align:left;background:transparent;border:1px solid transparent;border-radius:9px;
    padding:9px 12px;color:#475569;font-size:11px;font-weight:600;
}
QPushButton#nav:hover{background:#F1F5F9;color:#0F172A;}
QPushButton#nav:checked{
    background:#F0FDFA;color:#0F766E;font-weight:800;
    border:1px solid #5EEAD4;
}
QPushButton#nav:disabled{color:#94A3B8;}
QPushButton#primary{
    background:#0D9488;color:#FFFFFF;border:none;border-radius:8px;
    padding:9px 16px;font-weight:800;
}
QPushButton#primary:hover{background:#0F766E;}
QPushButton#secondary{
    background:#FFFFFF;color:#334155;border:1px solid #CBD5E1;
    border-radius:8px;padding:8px 14px;font-weight:700;
}
QPushButton#secondary:hover{background:#F1F5F9;color:#0F172A;border-color:#94A3B8;}
QPushButton#danger{
    background:#DC2626;color:#FFFFFF;border:none;border-radius:8px;
    padding:8px 14px;font-weight:800;
}
QPushButton#danger:hover{background:#B91C1C;}
QPushButton#tab{
    background:transparent;border:0;border-bottom:2px solid transparent;
    border-radius:0;padding:8px 12px;color:#64748B;font-weight:600;
}
QPushButton#tab:hover{color:#0F172A;}
QPushButton#tab:checked{color:#0D9488;border-bottom-color:#0D9488;font-weight:800;}
QLineEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox{
    background:#FFFFFF;border:1px solid #CBD5E1;border-radius:8px;
    padding:7px 10px;color:#0F172A;selection-background-color:#CCFBF1;selection-color:#0F172A;
}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus{border:1.5px solid #0D9488;}
QTableWidget{gridline-color:#E2E8F0;background:#FFFFFF;alternate-background-color:#F8FAFC;}
QHeaderView::section{
    background:#F1F5F9;color:#475569;padding:8px;border:0;
    border-bottom:1px solid #E2E8F0;font-weight:700;
}
QTableWidget::item{padding:8px;color:#0F172A;}
QTableWidget::item:selected{background:#CCFBF1;color:#0F766E;}
QScrollBar:vertical{background:#F1F5F9;width:8px;}
QScrollBar::handle:vertical{background:#CBD5E1;border-radius:4px;min-height:24px;}
QProgressBar{
    background:#E2E8F0;border:none;border-radius:6px;
    text-align:center;color:#475569;height:8px;
}
QProgressBar::chunk{background:#0D9488;border-radius:6px;}
QTabBar::tab{
    background:#FFFFFF;color:#475569;padding:8px 16px;margin-right:8px;
    border:1px solid #E2E8F0;border-radius:16px;
    font-weight:600;
}
QTabBar::tab:hover{color:#0F172A;background:#F1F5F9;}
QTabBar::tab:selected{
    color:#FFFFFF;background:#0D9488;border:1px solid #0D9488;font-weight:800;
}
QTabWidget::pane{
    border:none;background:transparent;margin-top:8px;
}
QToolTip{background:#0F172A;color:#FFFFFF;border:1px solid #334155;padding:6px;border-radius:6px;}
QLabel#warning{background:#FEF3C7;color:#92400E;border:1px solid #D97706;border-radius:8px;padding:8px;}
QSplitter::handle{background:#E2E8F0;}
"""

# ---------------------------------------------------------------------------
# Optional Dark Mode Theme (Configurable in Settings)
# ---------------------------------------------------------------------------
DARK_APP_QSS = """
QMainWindow,QWidget{
    background:#0B1120;color:#F8FAFC;
    font-family:"Inter","Noto Sans","Segoe UI",sans-serif;font-size:12px;
}
QFrame#sidebar{background:#0F172A;border-right:1px solid #1E293B;}
QFrame#topbar{background:#0F172A;border-bottom:1px solid #1E293B;}
QFrame#patientHeader{background:#111827;border:1px solid #0D9488;border-radius:12px;}
QFrame#card,QFrame#vitalCard{background:#111827;border:1px solid #1E293B;border-radius:12px;}
QFrame#soft{background:#1E293B;border:1px solid #334155;border-radius:10px;}
QFrame#hero{background:#134E4A;border:1px solid #0D9488;border-radius:12px;}
QLabel{background:transparent;}
QLabel#brand{color:#F8FAFC;font-size:17px;font-weight:900;}
QLabel#eyebrow{color:#5EEAD4;font-size:9px;font-weight:800;letter-spacing:0.9px;}
QLabel#title{color:#F8FAFC;font-size:22px;font-weight:900;}
QLabel#subtitle{color:#94A3B8;font-size:12px;font-weight:600;}
QLabel#muted{color:#94A3B8;font-size:10px;}
QLabel#metricValue{color:#F8FAFC;font-size:22px;font-weight:800;}
QLabel#bigValue{color:#F8FAFC;font-size:30px;font-weight:900;}
QLabel#sectionTitle{color:#F8FAFC;font-size:14px;font-weight:800;}
QLabel#smallCaps{color:#94A3B8;font-size:9px;font-weight:800;letter-spacing:0.8px;}
QLabel#dashboardWelcome{color:#F8FAFC;font-size:20px;font-weight:900;}
QLabel#dashboardDate{color:#94A3B8;font-size:11px;}
QLabel#dashboardClock{color:#5EEAD4;font-size:14px;font-weight:800;}
QLabel#brandAccent{color:#5EEAD4;font-size:16px;font-weight:900;}
QLabel#liveSignal{color:#34D399;font-weight:800;font-size:10px;}
QLabel#signalName{color:#CBD5E1;font-weight:700;font-size:10px;}
QLabel#signalValue{color:#F8FAFC;font-weight:800;font-size:11px;}
QPushButton#nav{
    text-align:left;background:transparent;border:none;border-radius:9px;
    padding:9px 12px;color:#94A3B8;font-size:11px;font-weight:600;
}
QPushButton#nav:hover{background:#1E293B;color:#F8FAFC;}
QPushButton#nav:checked{background:#0D9488;color:#FFFFFF;font-weight:800;}
QPushButton#primary{background:#0D9488;color:#FFFFFF;border:none;border-radius:8px;padding:9px 16px;font-weight:800;}
QPushButton#primary:hover{background:#14B8A6;}
QPushButton#secondary{background:#1E293B;color:#CBD5E1;border:1px solid #334155;border-radius:8px;padding:8px 14px;font-weight:700;}
QPushButton#danger{background:#DC2626;color:#FFFFFF;border:none;border-radius:8px;padding:8px 14px;font-weight:800;}
QLineEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox{
    background:#0F172A;border:1px solid #334155;border-radius:8px;padding:7px 10px;color:#F8FAFC;
}
QTableWidget{gridline-color:#1E293B;background:#111827;alternate-background-color:#0F172A;}
QHeaderView::section{background:#0F172A;color:#94A3B8;padding:8px;border:0;border-bottom:1px solid #1E293B;font-weight:700;}
QTabBar::tab{background:#111827;color:#94A3B8;padding:8px 16px;margin-right:8px;border:1px solid #1E293B;border-radius:16px;font-weight:600;}
QTabBar::tab:selected{color:#FFFFFF;background:#0D9488;border-color:#0D9488;font-weight:800;}
QTabWidget::pane{border:none;background:transparent;}
QProgressBar{background:#1E293B;border:none;border-radius:6px;height:8px;}
QProgressBar::chunk{background:#14B8A6;border-radius:6px;}
QLabel#warning{background:#451A03;color:#FDE68A;border:1px solid #B45309;border-radius:8px;padding:8px;}
"""

# Doctor-Only Clinical Header & Active Nav Overlay
DOCTOR_CLINICAL_OVERLAY_QSS = """
QFrame#topbar{
    background:#0F172A;
    border-bottom:1px solid #1E293B;
}
QFrame#topbar QLabel{
    color:#FFFFFF;
}
QPushButton#nav:checked{
    background:#0F172A;color:#FFFFFF;font-weight:800;border:1px solid #0F172A;
}
"""

# Default exported stylesheet is now Clean Clinical Light Theme
APP_QSS = LIGHT_APP_QSS


def get_app_qss(theme_mode: str = "light", is_doctor: bool = False) -> str:
    """Return full QSS for light/dark mode and optional clinician-only header."""
    base = DARK_APP_QSS if theme_mode == "dark" else LIGHT_APP_QSS
    if is_doctor:
        return base + "\n" + DOCTOR_CLINICAL_OVERLAY_QSS
    return base


# Per-disease subtle clinical accent vocabulary (clean light-first tokens)
_BRANCH_ACCENTS: Dict[str, Dict[str, str]] = {
    "pcos":           {"grad": "#0D9488", "grad_to": "#0F766E", "glow": "#0D9488", "accent": "#0F766E", "border": "#5EEAD4"},
    "endometriosis":  {"grad": "#E11D48", "grad_to": "#BE123C", "glow": "#E11D48", "accent": "#BE123C", "border": "#FDA4AF"},
    "diabetes":       {"grad": "#059669", "grad_to": "#047857", "glow": "#059669", "accent": "#047857", "border": "#6EE7B7"},
    "autonomic_pots": {"grad": "#4F46E5", "grad_to": "#4338CA", "glow": "#4F46E5", "accent": "#4338CA", "border": "#A5B4FC"},
    "thyroid":        {"grad": "#D97706", "grad_to": "#B45309", "glow": "#D97706", "accent": "#B45309", "border": "#FCD34D"},
}


def branch_accent_qss(meta) -> str:
    """Clean clinical accent overlay for the active disease care branch."""
    key = getattr(getattr(meta, "branch_id", None), "value", None) or "pcos"
    pal = _BRANCH_ACCENTS.get(key, _BRANCH_ACCENTS["pcos"])
    grad, accent, border = pal["grad"], pal["accent"], pal["border"]
    return f"""
    QPushButton#nav:checked{{
        background:{qss_tint(grad, 10)};
        color:{accent};font-weight:800;border:1px solid {border};
    }}
    QFrame#hero{{
        background:{qss_tint(grad, 7)};
        border:1px solid {border};border-radius:12px;
    }}
    QLabel#eyebrow{{color:{accent};}}
    QLabel#brandAccent{{color:{accent};}}
    QLabel#dashboardClock{{color:{accent};}}
    QProgressBar::chunk{{background:{grad};border-radius:6px;}}
    QLineEdit:focus,QComboBox:focus{{border:1.5px solid {grad};}}
    QTabBar::tab:selected{{
        color:#FFFFFF;background:{grad};border:1px solid {grad};font-weight:800;
    }}
    QPushButton#tab:checked{{color:{accent};border-bottom-color:{grad};}}
    """


def card(title, value, detail, parent=None, accent=None):
    frame = QFrame(parent)
    frame.setObjectName("card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(15, 13, 15, 13)
    lay.setSpacing(5)
    a = QLabel(title.upper())
    a.setObjectName("eyebrow")
    lay.addWidget(a)
    b = QLabel(value)
    b.setObjectName("metricValue")
    b.setWordWrap(True)
    if accent:
        b.setStyleSheet(f"color:{accent};")
    frame.value_label = b
    frame.title_label = a
    lay.addWidget(b)
    c = QLabel(detail)
    c.setObjectName("muted")
    c.setWordWrap(True)
    lay.addWidget(c)
    return frame


def section_header(title, detail=""):
    box = QFrame()
    box.setObjectName("soft")
    row = QHBoxLayout(box)
    row.setContentsMargins(13, 10, 13, 10)
    col = QVBoxLayout()
    col.setSpacing(2)
    a = QLabel(title)
    a.setObjectName("sectionTitle")
    col.addWidget(a)
    if detail:
        b = QLabel(detail)
        b.setObjectName("muted")
        b.setWordWrap(True)
        col.addWidget(b)
    row.addLayout(col)
    row.addStretch()
    return box


def pill(text, bg="#F0FDFA", fg="#0F766E", parent=None):
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid #5EEAD4;"
        "border-radius:11px;padding:4px 10px;font-weight:700;font-size:10px;"
    )
    return x


def status_badge(text, kind="neutral", parent=None):
    palette = {
        "good":        ("#D1FAE5", "#047857", "#6EE7B7"),
        "fair":        ("#FEF3C7", "#92400E", "#FCD34D"),
        "poor":        ("#FEE2E2", "#B91C1C", "#FCA5A5"),
        "info":        ("#EEF2FF", "#4338CA", "#A5B4FC"),
        "neutral":     ("#F1F5F9", "#475569", "#CBD5E1"),
        "measured":    ("#CCFBF1", "#0F766E", "#5EEAD4"),
        "derived":     ("#EEF2FF", "#4338CA", "#A5B4FC"),
        "demo":        ("#FEF3C7", "#92400E", "#FCD34D"),
        "model":       ("#EEF2FF", "#4338CA", "#A5B4FC"),
        "unavailable": ("#FEE2E2", "#B91C1C", "#FCA5A5"),
        "connected":   ("#D1FAE5", "#047857", "#6EE7B7"),
        "connecting":  ("#FEF3C7", "#92400E", "#FCD34D"),
        "disconnected":("#FEE2E2", "#B91C1C", "#FCA5A5"),
        "success":     ("#D1FAE5", "#047857", "#6EE7B7"),
        "warning":     ("#FEF3C7", "#92400E", "#FCD34D"),
        "danger":      ("#FEE2E2", "#B91C1C", "#FCA5A5"),
    }
    bg, fg, border = palette.get(kind, palette["neutral"])
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid {border};"
        "border-radius:10px;padding:4px 9px;font-weight:800;font-size:10px;"
    )
    return x
