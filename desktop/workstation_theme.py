"""Shared ENDO-TWIN V8.6 reference-inspired workstation visual language."""
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QHBoxLayout

APP_QSS = """
QMainWindow,QWidget{
    background:#080c16;color:#f8fafc;
    font-family:"Inter","Noto Sans","Segoe UI",sans-serif;font-size:12px;
}
QFrame#sidebar{
    background:#090e1a;border-right:1px solid #162033;
}
QFrame#topbar{
    background:#090e1a;border-bottom:1px solid #162033;
}
QFrame#patientHeader{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #141c2e,stop:1 #0c1527);
    border:1px solid #1f2d48;border-radius:14px;
}
QFrame#card{
    background:#0d1424;border:1px solid #1b263b;border-radius:14px;
}
QFrame#soft{
    background:#111927;border:1px solid #1e293b;border-radius:12px;
}
QFrame#hero{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1a163a,stop:1 #0c152c);
    border:1px solid #2e265c;border-radius:14px;
}
QLabel#brand{color:#f8fafc;font-size:19px;font-weight:900;}
QLabel#eyebrow{color:#38bdf8;font-size:9px;font-weight:800;letter-spacing:1px;}
QLabel#title{color:#f8fafc;font-size:26px;font-weight:900;}
QLabel#subtitle{color:#94a3b8;font-size:12px;font-weight:600;}
QLabel#muted{color:#64748b;font-size:10px;}
QLabel#metricValue{color:#f8fafc;font-size:24px;font-weight:800;}
QLabel#bigValue{color:#f8fafc;font-size:34px;font-weight:900;}
QLabel#sectionTitle{color:#f8fafc;font-size:14px;font-weight:800;}
QLabel#smallCaps{color:#64748b;font-size:9px;font-weight:800;letter-spacing:0.8px;}
QLabel#dashboardWelcome{color:#f8fafc;font-size:22px;font-weight:900;}
QLabel#dashboardDate{color:#94a3b8;font-size:11px;}
QLabel#dashboardClock{color:#38bdf8;font-size:15px;font-weight:800;}
QLabel#brandAccent{color:#38bdf8;font-size:18px;font-weight:900;}
QLabel#liveSignal{color:#34d399;font-weight:800;font-size:10px;}
QLabel#signalName{color:#cbd5e1;font-weight:700;font-size:10px;}
QLabel#signalValue{color:#f8fafc;font-weight:800;font-size:11px;}
QPushButton#nav{
    text-align:left;background:transparent;border:none;border-radius:8px;
    padding:9px 10px;color:#94a3b8;font-size:11px;font-weight:600;
}
QPushButton#nav:hover{background:#131c2e;color:#f1f5f9;}
QPushButton#nav:checked{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #4f46e5,stop:1 #3b82f6);
    color:#ffffff;font-weight:800;
}
QPushButton#nav:disabled{color:#475569;}
QPushButton#primary{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #4f46e5,stop:1 #3b82f6);
    color:white;border:none;border-radius:8px;padding:9px 16px;font-weight:800;
}
QPushButton#primary:hover{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #6366f1,stop:1 #60a5fa);
}
QPushButton#secondary{
    background:#1e293b;color:#cbd5e1;border:1px solid #334155;
    border-radius:8px;padding:8px 14px;font-weight:700;
}
QPushButton#secondary:hover{background:#334155;color:#f8fafc;}
QPushButton#danger{
    background:#be123c;color:white;border:none;
    border-radius:8px;padding:8px 14px;font-weight:800;
}
QPushButton#danger:hover{background:#e11d48;}
QPushButton#tab{
    background:transparent;border:0;border-bottom:2px solid transparent;
    border-radius:0;padding:8px 12px;color:#64748b;font-weight:600;
}
QPushButton#tab:hover{color:#cbd5e1;}
QPushButton#tab:checked{color:#38bdf8;border-bottom-color:#38bdf8;font-weight:800;}
QLineEdit,QTextEdit,QListWidget,QTableWidget,QComboBox,QSpinBox,QDoubleSpinBox{
    background:#0f172a;border:1px solid #1e293b;border-radius:8px;
    padding:8px;color:#f8fafc;selection-background-color:#1e293b;
}
QLineEdit:focus,QComboBox:focus{border-color:#38bdf8;}
QTableWidget{gridline-color:#162033;background:#0d1424;}
QHeaderView::section{
    background:#090e1a;color:#94a3b8;padding:8px;border:0;
    border-bottom:1px solid #1e293b;font-weight:700;
}
QTableWidget::item{padding:8px;}
QTableWidget::item:selected{background:#1e293b;color:#38bdf8;}
QScrollBar:vertical{background:#090e1a;width:8px;}
QScrollBar::handle:vertical{background:#1e293b;border-radius:4px;min-height:24px;}
QProgressBar{
    background:#0f172a;border:1px solid #1e293b;border-radius:6px;
    text-align:center;color:#94a3b8;height:8px;
}
QProgressBar::chunk{background:#38bdf8;border-radius:6px;}
QTabBar::tab{background:transparent;color:#64748b;padding:8px 14px;border:0;border-bottom:2px solid transparent;}
QTabBar::tab:hover{color:#cbd5e1;}
QTabBar::tab:selected{color:#38bdf8;border-bottom:2px solid #38bdf8;font-weight:800;}
QToolTip{background:#090e1a;color:#ffffff;border:1px solid #1e293b;padding:6px;border-radius:6px;}
QLabel#warning{background:#3b2910;color:#ffd47a;border:1px solid #71521d;border-radius:8px;padding:8px;}
QSplitter::handle{background:#162033;}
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

def pill(text, bg="#E8F3F4", fg="#0B6670", parent=None):
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid {bg};"
        "border-radius:9px;padding:5px 8px;font-weight:800;font-size:10px;"
    )
    return x

def status_badge(text, kind="neutral", parent=None):
    palette = {
        "good": ("#0d2f22", "#46e5b3", "#1d6b4f"),
        "fair": ("#3d2b07", "#ffc038", "#7a5611"),
        "poor": ("#3d1116", "#ff6b7b", "#80232e"),
        "info": ("#0e2a47", "#5bb7ff", "#1e568a"),
        "neutral": ("#141f33", "#98aec2", "#2a3c5c"),
        "measured": ("#09333b", "#3dd6e0", "#155e69"),
        "derived": ("#251c42", "#b49dff", "#48377d"),
        "demo": ("#3a2807", "#ffb834", "#735010"),
        "model": ("#251c42", "#b49dff", "#48377d"),
        "unavailable": ("#2a141b", "#ea7d8c", "#5c2534"),
        "connected": ("#0d2f22", "#46e5b3", "#1d6b4f"),
        "connecting": ("#3d2b07", "#ffc038", "#7a5611"),
        "disconnected": ("#3d1116", "#ff6b7b", "#80232e"),
        "success": ("#0d2f22", "#46e5b3", "#1d6b4f"),
        "warning": ("#3d2b07", "#ffc038", "#7a5611"),
        "danger": ("#3d1116", "#ff6b7b", "#80232e"),
    }
    bg, fg, border = palette.get(kind, palette["neutral"])
    x = QLabel(text, parent)
    x.setStyleSheet(
        f"background:{bg};color:{fg};border:1px solid {border};"
        "border-radius:9px;padding:5px 9px;font-weight:800;font-size:10px;"
    )
    return x
