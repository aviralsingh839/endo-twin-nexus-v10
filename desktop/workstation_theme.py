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
# Bio-Telemetry Twin Core Dark Theme (Stitch Design System — Default for Patient/Doctor)
# ---------------------------------------------------------------------------
DARK_APP_QSS = """
QMainWindow,QWidget{
    background:#0D0B14;color:#F2EDF8;
    font-family:"Space Grotesk","Inter","Noto Sans","Segoe UI",sans-serif;font-size:12px;
}
QFrame#sidebar{
    background:#151220;
    border-right:1px solid rgba(184, 161, 245, 16%);
}
QFrame#topbar{
    background:#151220;
    border-bottom:1px solid rgba(184, 161, 245, 16%);
}
QFrame#patientHeader{
    background:#1C182B;
    border:1px solid rgba(184, 161, 245, 28%);border-radius:10px;
}
QFrame#card,QFrame#vitalCard{
    background:#1C182B;
    border:1px solid rgba(184, 161, 245, 16%);border-radius:10px;
}
QFrame#soft{
    background:#282039;
    border:1px solid rgba(164, 155, 184, 14%);border-radius:8px;
}
QFrame#hero{
    background:#1C182B;
    border:1px solid rgba(184, 161, 245, 26%);border-radius:10px;
}
QLabel{background:transparent;border:none;}
QLabel#brand{color:#F2EDF8;font-size:16px;font-weight:800;letter-spacing:0.6px;}
QLabel#eyebrow{color:#B8A1F5;font-size:9px;font-weight:800;letter-spacing:1.0px;}
QLabel#title{color:#F2EDF8;font-size:22px;font-weight:800;}
QLabel#subtitle{color:#A49BB8;font-size:12px;font-weight:500;}
QLabel#muted{color:#A49BB8;font-size:10px;}
QLabel#metricValue{color:#D8C9FF;font-size:24px;font-weight:800;}
QLabel#bigValue{color:#D8C9FF;font-size:32px;font-weight:800;}
QLabel#sectionTitle{color:#F2EDF8;font-size:14px;font-weight:700;}
QLabel#smallCaps{color:#A49BB8;font-size:9px;font-weight:700;letter-spacing:1.0px;}
QLabel#dashboardWelcome{color:#F2EDF8;font-size:20px;font-weight:800;}
QLabel#dashboardDate{color:#A49BB8;font-size:11px;}
QLabel#dashboardClock{color:#B8A1F5;font-size:13px;font-weight:700;}
QLabel#brandAccent{color:#B8A1F5;font-size:15px;font-weight:800;}
QLabel#liveSignal{color:#6DD6A0;font-weight:800;font-size:10px;}
QLabel#signalName{color:#F2EDF8;font-weight:700;font-size:10px;}
QLabel#signalValue{color:#F2EDF8;font-weight:800;font-size:11px;}
QPushButton#nav{
    text-align:left;background:transparent;border:1px solid transparent;border-radius:8px;
    padding:9px 12px;color:#F2EDF8;font-size:11px;font-weight:600;
}
QPushButton#nav:hover{background:#282039;color:#F2EDF8;border:1px solid rgba(184, 161, 245, 16%);}
QPushButton#nav:checked{
    background:#B8A1F5;color:#0D0B14;font-weight:800;
    border:1px solid #B8A1F5;
}
QPushButton#primary{
    background:#B8A1F5;color:#0D0B14;border:none;border-radius:8px;
    padding:9px 16px;font-weight:800;
}
QPushButton#primary:hover{background:#1C182B;}
QPushButton#secondary{
    background:#1C182B;color:#B8A1F5;border:1px solid rgba(184, 161, 245, 32%);
    border-radius:8px;padding:8px 14px;font-weight:700;
}
QPushButton#secondary:hover{background:#282039;border-color:#B8A1F5;color:#D8C9FF;}
QPushButton#danger{
    background:rgba(239, 115, 127, 14%);color:#EF737F;border:1px solid #B8A1F5;
    border-radius:8px;padding:8px 14px;font-weight:800;
}
QPushButton#danger:hover{background:#EF737F;color:#0D0B14;}
QPushButton#tab{
    background:transparent;border:0;border-bottom:2px solid transparent;
    border-radius:0;padding:8px 12px;color:#A49BB8;font-weight:600;
}
QPushButton#tab:hover{color:#F2EDF8;}
QPushButton#tab:checked{color:#B8A1F5;border-bottom-color:#B8A1F5;font-weight:800;}
QLineEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox{
    background:#151220;border:1px solid rgba(164, 155, 184, 22%);border-radius:6px;
    padding:7px 10px;color:#F2EDF8;selection-background-color:#B8A1F5;selection-color:#0D0B14;
}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus{border:1px solid #B8A1F5;}
QTableWidget{gridline-color:rgba(164, 155, 184, 12%);background:#1C182B;alternate-background-color:#151220;}
QHeaderView::section{
    background:#151220;color:#F2EDF8;padding:8px;border:0;
    border-bottom:1px solid rgba(184, 161, 245, 18%);font-weight:700;
}
QTableWidget::item{padding:8px;color:#F2EDF8;}
QTableWidget::item:selected{background:rgba(184, 161, 245, 18%);color:#D8C9FF;}
QScrollBar:vertical{background:#151220;width:7px;border-radius:3px;}
QScrollBar::handle:vertical{background:#1C182B;border-radius:3px;min-height:24px;}
QScrollBar::handle:vertical:hover{background:#B8A1F5;}
QTabBar::tab{
    background:#282039;color:#F2EDF8;padding:7px 15px;margin-right:6px;
    border:1px solid rgba(164, 155, 184, 16%);border-radius:8px;font-weight:600;
}
QTabBar::tab:hover{color:#F2EDF8;border-color:rgba(184, 161, 245, 35%);}
QTabBar::tab:selected{color:#0D0B14;background:#B8A1F5;border-color:#B8A1F5;font-weight:800;}
QTabWidget::pane{border:none;background:transparent;}
QProgressBar{background:#30283F;border:none;border-radius:4px;height:6px;text-align:center;color:#F2EDF8;}
QProgressBar::chunk{background:#6DD6A0;border-radius:4px;}
QToolTip{background:#282039;color:#F2EDF8;border:1px solid rgba(184, 161, 245, 35%);padding:6px;border-radius:6px;}
QLabel#warning{background:rgba(242, 192, 120, 14%);color:#F2C078;border:1px solid rgba(242, 192, 120, 45%);border-radius:8px;padding:8px;}
QSplitter::handle{background:rgba(184, 161, 245, 16%);}
"""

# Doctor-Only Clinical Header & Active Nav Overlay
DOCTOR_CLINICAL_OVERLAY_QSS = """
QFrame#topbar{
    background:#151220;
    border-bottom:1px solid rgba(184, 161, 245, 22%);
}
QFrame#topbar QLabel{
    color:#F2EDF8;
}
QPushButton#nav:checked{
    background:#B8A1F5;color:#0D0B14;font-weight:800;border:1px solid #B8A1F5;
}
"""

# Default exported stylesheet is Clean Clinical Light Theme (preserves light-mode compatibility)
APP_QSS = LIGHT_APP_QSS


def get_app_qss(theme_mode: str = "light", is_doctor: bool = False) -> str:
    """Return full QSS for light/dark mode and optional clinician-only header."""
    base = DARK_APP_QSS if theme_mode == "dark" else LIGHT_APP_QSS
    if is_doctor:
        return base + "\n" + DOCTOR_CLINICAL_OVERLAY_QSS
    return base


# Per-disease subtle clinical accent vocabulary (clean light-first tokens)
_BRANCH_ACCENTS: Dict[str, Dict[str, str]] = {
    "pcos":           {"grad": "#B8A1F5", "grad_to": "#D8C9FF", "glow": "#B8A1F5", "accent": "#D8C9FF", "border": "#9675DC"},
    "endometriosis":  {"grad": "#eba9c6", "grad_to": "#f7c6db", "glow": "#eba9c6", "accent": "#f7c6db", "border": "#c18aa2"},
    "diabetes":       {"grad": "#99d9c2", "grad_to": "#b5ead8", "glow": "#99d9c2", "accent": "#b5ead8", "border": "#83b6a4"},
    "autonomic_pots": {"grad": "#aebcf1", "grad_to": "#cad3ff", "glow": "#aebcf1", "accent": "#cad3ff", "border": "#909dcc"},
    "thyroid":        {"grad": "#ebc096", "grad_to": "#f9d8b7", "glow": "#ebc096", "accent": "#f9d8b7", "border": "#c29d7b"},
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
        color:#0D0B14;background:{grad};border:1px solid {grad};font-weight:800;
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


def pill(text, bg="#1C182B", fg="#D8C9FF", parent=None):
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid #30283F;"
        "border-radius:11px;padding:4px 10px;font-weight:700;font-size:10px;"
    )
    return x


def status_badge(text, kind="neutral", parent=None):
    palette = {
        "good":        ("#1C182B", "#6DD6A0", "#30283F"),
        "fair":        ("#1C182B", "#F2C078", "#30283F"),
        "poor":        ("#1C182B", "#EF737F", "#30283F"),
        "info":        ("#1C182B", "#B8A1F5", "#30283F"),
        "neutral":     ("#1C182B", "#A49BB8", "#30283F"),
        "measured":    ("#1C182B", "#B8A1F5", "#30283F"),
        "derived":     ("#1C182B", "#B8A1F5", "#30283F"),
        "demo":        ("#1C182B", "#F2C078", "#30283F"),
        "model":       ("#1C182B", "#B8A1F5", "#30283F"),
        "unavailable": ("#1C182B", "#EF737F", "#30283F"),
        "connected":   ("#1C182B", "#6DD6A0", "#30283F"),
        "connecting":  ("#1C182B", "#F2C078", "#30283F"),
        "disconnected":("#1C182B", "#EF737F", "#30283F"),
        "success":     ("#1C182B", "#6DD6A0", "#30283F"),
        "warning":     ("#1C182B", "#F2C078", "#30283F"),
        "danger":      ("#1C182B", "#EF737F", "#30283F"),
    }
    bg, fg, border = palette.get(kind, palette["neutral"])
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid {border};"
        "border-radius:10px;padding:4px 9px;font-weight:800;font-size:10px;"
    )
    return x
