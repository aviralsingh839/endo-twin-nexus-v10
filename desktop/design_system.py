"""ENDO-TWIN NEXUS — Unified Clinical Design System, SVG Icon Loader & Smart Widgets.

Implements the visual language and reusable widgets specified in:
- docs/ui_references/UI_REFERENCE_INDEX.md
- docs/ui_references/00_brand_logo_and_icons.png
- docs/ui_references/icons/*.svg
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import QByteArray, QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

# ---------------------------------------------------------------------------
# Paths & Color Tokens
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = PROJECT_ROOT / "docs" / "ui_references" / "icons"

LIGHT_TOKENS: Dict[str, str] = {
    "canvas": "#F8FAFC",
    "surface": "#FFFFFF",
    "subtle": "#F1F5F9",
    "border": "#E2E8F0",
    "border_teal": "#5EEAD4",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "text_muted": "#64748B",
    "teal": "#0D9488",
    "teal_dark": "#0F766E",
    "teal_tint": "#F0FDFA",
    "teal_soft": "#CCFBF1",
    "indigo": "#4F46E5",
    "indigo_soft": "#EEF2FF",
    "navy": "#0F172A",
    "healthy": "#059669",
    "healthy_soft": "#D1FAE5",
    "caution": "#D97706",
    "caution_soft": "#FEF3C7",
    "alert": "#DC2626",
    "alert_soft": "#FEE2E2",
}

DARK_TOKENS: Dict[str, str] = {
    "canvas": "#0D0B14",
    "surface": "#1C182B",
    "subtle": "#282039",
    "border": "#30283F",
    "border_teal": "#B8A1F5",
    "text_primary": "#F2EDF8",
    "text_secondary": "#A49BB8",
    "text_muted": "#A49BB8",
    "teal": "#B8A1F5",
    "teal_dark": "#D8C9FF",
    "teal_tint": "#151220",
    "teal_soft": "#282039",
    "indigo": "#9675DC",
    "indigo_soft": "#282039",
    "navy": "#151220",
    "healthy": "#6DD6A0",
    "healthy_soft": "#1C182B",
    "caution": "#F2C078",
    "caution_soft": "#1C182B",
    "alert": "#EF737F",
    "alert_soft": "#1C182B",
}

_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\u231A-\u231B"
    "\u23F0-\u23FA"
    "\u25A0-\u25FF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "\uFE0F"
    "]+",
    flags=re.UNICODE,
)


def strip_emojis(text: str) -> str:
    """Remove decorative emojis and collapse extra whitespace."""
    if not text:
        return ""
    cleaned = _EMOJI_PATTERN.sub("", str(text))
    return re.sub(r"\s{2,}", " ", cleaned).strip()


# ---------------------------------------------------------------------------
# SVG Icon & Logo Loader
# ---------------------------------------------------------------------------
def icon_path(name: str) -> Path:
    """Return path to a production SVG icon or brand logo."""
    if name in ("logo", "logo_endo_twin_nexus"):
        return ICONS_DIR / "logo_endo_twin_nexus.svg"
    clean = name.replace("icon_", "").replace(".svg", "")
    return ICONS_DIR / f"icon_{clean}.svg"


def load_svg_pixmap(name: str, color: Optional[str] = None, size: int = 20) -> QPixmap:
    """Render an SVG from docs/ui_references/icons/ into a crisp QPixmap."""
    path = icon_path(name)
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    if not path.exists():
        return pm
    svg_text = path.read_text(encoding="utf-8")
    if color and name not in ("logo", "logo_endo_twin_nexus"):
        svg_text = re.sub(r'stroke="#?[0-9A-Fa-f]{3,6}"', f'stroke="{color}"', svg_text)
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pm


def load_svg_icon(name: str, color: str = "#475569", size: int = 20) -> QIcon:
    """Return a QIcon backed by our uniform 1.5px stroke SVG icons."""
    return QIcon(load_svg_pixmap(name, color=color, size=size))


# ---------------------------------------------------------------------------
# Pure Unit Conversion Helpers (Lossless Bidirectional Math)
# ---------------------------------------------------------------------------
def cm_to_ft_in(cm: float) -> Tuple[int, float]:
    """Convert centimeters to (feet, inches) rounded to 1 decimal place."""
    total_inches = float(cm) / 2.54
    feet = int(total_inches // 12)
    inches = round(total_inches - feet * 12, 1)
    if inches >= 12.0:
        feet += 1
        inches = 0.0
    return feet, inches


def ft_in_to_cm(feet: float, inches: float) -> float:
    """Convert feet & inches to centimeters rounded to 1 decimal place."""
    return round((float(feet) * 12.0 + float(inches)) * 2.54, 1)


def kg_to_lb(kg: float) -> float:
    return round(float(kg) * 2.20462262, 1)


def lb_to_kg(lb: float) -> float:
    return round(float(lb) / 2.20462262, 1)


def c_to_f(celsius: float) -> float:
    return round((float(celsius) * 9.0 / 5.0) + 32.0, 2)


def f_to_c(fahrenheit: float) -> float:
    return round((float(fahrenheit) - 32.0) * 5.0 / 9.0, 2)


def mgdl_to_mmoll(mg_dl: float) -> float:
    return round(float(mg_dl) / 18.0182, 2)


def mmoll_to_mgdl(mmol_l: float) -> float:
    return round(float(mmol_l) * 18.0182, 1)


def format_height_dual(cm: float, primary_unit: str = "ft_in") -> str:
    ft, inch = cm_to_ft_in(cm)
    if primary_unit == "ft_in":
        return f"{ft} ft {inch:g} in ({cm:.1f} cm)"
    return f"{cm:.1f} cm ({ft} ft {inch:g} in)"


def format_weight_dual(kg: float, primary_unit: str = "kg") -> str:
    lb = kg_to_lb(kg)
    if primary_unit == "lb":
        return f"{lb:.1f} lb ({kg:.1f} kg)"
    return f"{kg:.1f} kg ({lb:.1f} lb)"


def format_temp(celsius: float, unit: str = "c") -> str:
    if unit == "f":
        return f"{c_to_f(celsius):.1f} °F"
    return f"{celsius:.1f} °C"


def format_glucose(mg_dl: float, unit: str = "mg_dl") -> str:
    if unit == "mmol_l":
        return f"{mgdl_to_mmoll(mg_dl):.1f} mmol/L"
    return f"{mg_dl:.0f} mg/dL"


# ---------------------------------------------------------------------------
# Persisted Display Mode & Unit Preferences (Default: Normal Person View)
# ---------------------------------------------------------------------------
VALID_DISPLAY_MODES = ("normal", "informed", "clinical")
DISPLAY_MODE_LABELS = {
    "normal": "Normal Person View (Default)",
    "informed": "Informed Patient View",
    "clinical": "Clinical / Advanced View",
}


@dataclass
class DisplayPreferences:
    display_mode: str = "normal"   # Default: Normal Person View
    theme_mode: str = "light"      # Default: Clean Clinical Light Mode
    height_unit: str = "ft_in"     # "ft_in" or "cm"
    weight_unit: str = "kg"        # "kg" or "lb"
    temp_unit: str = "c"           # "c" or "f"
    glucose_unit: str = "mg_dl"    # "mg_dl" or "mmol_l"

    def unit_summary_badge(self) -> str:
        h = "ft & in" if self.height_unit == "ft_in" else "cm"
        w = "kg" if self.weight_unit == "kg" else "lb"
        t = "°C" if self.temp_unit == "c" else "°F"
        return f"{h} | {w} | {t}"


class DisplayPreferencesManager:
    """Persists display & unit settings locally and notifies subscribers."""

    def __init__(self, config_path: Optional[Path] = None):
        self._path = config_path or (PROJECT_ROOT / "data" / "ui_display_prefs.json")
        self._prefs = DisplayPreferences()
        self._listeners: List[Callable[[DisplayPreferences], None]] = []
        self.load()

    @property
    def prefs(self) -> DisplayPreferences:
        return self._prefs

    def load(self) -> DisplayPreferences:
        try:
            if self._path.exists():
                raw = json.loads(self._path.read_text(encoding="utf-8"))
                dm = raw.get("display_mode", "normal")
                if dm not in VALID_DISPLAY_MODES:
                    dm = "normal"
                self._prefs = DisplayPreferences(
                    display_mode=dm,
                    theme_mode=raw.get("theme_mode", "light") if raw.get("theme_mode") in ("light", "dark") else "light",
                    height_unit=raw.get("height_unit", "ft_in") if raw.get("height_unit") in ("ft_in", "cm") else "ft_in",
                    weight_unit=raw.get("weight_unit", "kg") if raw.get("weight_unit") in ("kg", "lb") else "kg",
                    temp_unit=raw.get("temp_unit", "c") if raw.get("temp_unit") in ("c", "f") else "c",
                    glucose_unit=raw.get("glucose_unit", "mg_dl") if raw.get("glucose_unit") in ("mg_dl", "mmol_l") else "mg_dl",
                )
        except Exception:
            self._prefs = DisplayPreferences()
        return self._prefs

    def save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(asdict(self._prefs), indent=2), encoding="utf-8")
        except Exception:
            pass

    def update(self, **kwargs) -> DisplayPreferences:
        changed = False
        for k, v in kwargs.items():
            if hasattr(self._prefs, k) and getattr(self._prefs, k) != v:
                if k == "display_mode" and v not in VALID_DISPLAY_MODES:
                    continue
                setattr(self._prefs, k, v)
                changed = True
        if changed:
            self.save()
            for cb in list(self._listeners):
                try:
                    cb(self._prefs)
                except Exception:
                    pass
        return self._prefs

    def subscribe(self, cb: Callable[[DisplayPreferences], None]) -> None:
        if cb not in self._listeners:
            self._listeners.append(cb)


_GLOBAL_PREFS: Optional[DisplayPreferencesManager] = None


def get_display_prefs() -> DisplayPreferencesManager:
    global _GLOBAL_PREFS
    if _GLOBAL_PREFS is None:
        _GLOBAL_PREFS = DisplayPreferencesManager()
    return _GLOBAL_PREFS


def format_metric_for_mode(
    metric_key: str,
    raw_value: float,
    display_mode: str = "normal",
    prefs: Optional[DisplayPreferences] = None,
) -> Tuple[str, str, str]:
    """Return (label, formatted_value, status_text) adapted to Normal / Informed / Clinical view."""
    p = prefs or get_display_prefs().prefs
    if metric_key == "hr":
        status = "Healthy Resting" if 55 <= raw_value <= 85 else ("Elevated" if raw_value > 85 else "Low Resting")
        if display_mode == "normal":
            return "Heart Rate", f"{raw_value:.0f} bpm", status
        if display_mode == "informed":
            return "Resting Heart Rate (HR)", f"{raw_value:.0f} bpm (Norm 60–80)", status
        return "PPG Heart Rate (Mean)", f"{raw_value:.1f} bpm", status
    if metric_key == "hrv":
        status = "Good Balance" if raw_value >= 40 else ("Mild Stress" if raw_value >= 28 else "Suppressed")
        if display_mode == "normal":
            calm = "Calm" if raw_value >= 40 else ("Moderate" if raw_value >= 28 else "Strained")
            return "Stress & Recovery", f"{calm} ({raw_value:.0f} ms)", status
        if display_mode == "informed":
            return "HRV (RMSSD)", f"{raw_value:.0f} ms (Target >=40)", status
        return "Autonomic HRV (RMSSD)", f"{raw_value:.1f} ms", status
    if metric_key == "temp":
        t_str = format_temp(raw_value, p.temp_unit)
        status = "Normal Zone" if 35.8 <= raw_value <= 37.0 else "Outside Typical Band"
        if display_mode == "normal":
            return "Skin Temperature", t_str, status
        if display_mode == "informed":
            return "Basal / Skin Temp", t_str, status
        return "Thermistor Skin Temp", t_str, status
    if metric_key == "gsr":
        status = "Calm" if raw_value <= 0.35 else ("Moderate Arousal" if raw_value <= 0.65 else "High Stress")
        if display_mode == "normal":
            return "Calmness Signal", status, "Balanced" if raw_value <= 0.35 else "Active"
        if display_mode == "informed":
            return "Stress Conductance (GSR)", f"{raw_value:.2f} µS", status
        return "EDA / GSR Tonic", f"{raw_value:.3f} µS", status
    return metric_key.title(), f"{raw_value:g}", "Active"


# ---------------------------------------------------------------------------
# Reusable Smart Widgets
# ---------------------------------------------------------------------------
class HealthyRangeBarWidget(QWidget):
    """Horizontal comparison bar showing Low / Healthy Range (shaded) / High + reading marker."""

    def __init__(
        self,
        value_ratio: float = 0.5,
        healthy_low: float = 0.25,
        healthy_high: float = 0.72,
        left_label: str = "Low",
        mid_label: str = "Healthy Range vs Your Reading",
        right_label: str = "High",
        marker_color: str = "#0D9488",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._value_ratio = max(0.05, min(0.95, float(value_ratio)))
        self._low = max(0.05, min(0.90, float(healthy_low)))
        self._high = max(self._low + 0.05, min(0.95, float(healthy_high)))
        self._left_label = left_label
        self._mid_label = mid_label
        self._right_label = right_label
        self._marker_color = QColor(marker_color)
        self.setMinimumHeight(34)
        self.setMaximumHeight(38)

    def set_reading(self, value_ratio: float, marker_color: Optional[str] = None, mid_label: Optional[str] = None):
        self._value_ratio = max(0.05, min(0.95, float(value_ratio)))
        if marker_color:
            self._marker_color = QColor(marker_color)
        if mid_label is not None:
            self._mid_label = mid_label
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = self.width()
        bar_h = 8.0
        bar_y = 6.0
        pad = 6.0
        usable = max(20.0, w - pad * 2)

        # Track
        track = QPainterPath()
        track.addRoundedRect(QRectF(pad, bar_y, usable, bar_h), 4.0, 4.0)
        p.fillPath(track, QColor("#E2E8F0"))

        # Shaded Healthy Range
        hz = QPainterPath()
        hz.addRoundedRect(
            QRectF(pad + usable * self._low, bar_y, usable * (self._high - self._low), bar_h),
            4.0,
            4.0,
        )
        p.fillPath(hz, QColor("#A7F3D0"))

        # Marker dot
        mx = pad + usable * self._value_ratio
        p.setBrush(QBrush(self._marker_color))
        p.setPen(QPen(QColor("#FFFFFF"), 2.0))
        p.drawEllipse(QPointF(mx, bar_y + bar_h / 2.0), 6.0, 6.0)
        p.setBrush(Qt.BrushStyle.NoBrush)

        # Labels
        p.setFont(QFont("Inter", 8))
        p.setPen(QColor("#64748B"))
        p.drawText(QRectF(pad, bar_y + 13, usable * 0.25, 16), Qt.AlignmentFlag.AlignLeft, self._left_label)
        p.setPen(QColor("#059669"))
        p.drawText(QRectF(pad, bar_y + 13, usable, 16), Qt.AlignmentFlag.AlignCenter, self._mid_label)
        p.setPen(QColor("#64748B"))
        p.drawText(
            QRectF(pad + usable * 0.75, bar_y + 13, usable * 0.25, 16),
            Qt.AlignmentFlag.AlignRight,
            self._right_label,
        )


class InfoPopoverButton(QPushButton):
    """Circular (i) button that opens a crisp calculation-impact popover."""

    def __init__(
        self,
        title: str,
        what_it_is: str,
        what_it_changes: str,
        how_calculated: str = "",
        parent: Optional[QWidget] = None,
    ):
        super().__init__("i", parent)
        self.info_title = title
        self.what_it_is = what_it_is
        self.what_it_changes = what_it_changes
        self.how_calculated = how_calculated
        self._popup: Optional[QFrame] = None

        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("infoPopoverBtn")
        self.setToolTip(f"{title} — Click for calculation impact")
        self.setStyleSheet(
            "QPushButton#infoPopoverBtn {"
            "  background:#F1F5F9; color:#475569; border:1px solid #CBD5E1;"
            "  border-radius:11px; font-weight:800; font-size:10px; padding:0px;"
            "}"
            "QPushButton#infoPopoverBtn:hover {"
            "  background:#CCFBF1; color:#0F766E; border-color:#0D9488;"
            "}"
        )
        self.clicked.connect(self.show_popover)

    def build_popover_text(self) -> str:
        lines = [
            f"What it is: {self.what_it_is}",
            f"What it changes: {self.what_it_changes}",
        ]
        if self.how_calculated:
            lines.append(f"How it is used: {self.how_calculated}")
        return "\n".join(lines)

    def show_popover(self):
        if self._popup is not None:
            self._popup.close()
        pop = QFrame(None, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        pop.setObjectName("infoPopoverCard")
        pop.setStyleSheet(
            "QFrame#infoPopoverCard {"
            "  background:#FFFFFF; border:1.5px solid #0D9488; border-radius:10px;"
            "}"
        )
        lay = QVBoxLayout(pop)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        hdr = QLabel(f"(i)  {self.info_title}")
        hdr.setStyleSheet("color:#0F766E; font-weight:800; font-size:11px; background:transparent;")
        hdr.setWordWrap(True)
        lay.addWidget(hdr)

        body = QLabel(self.build_popover_text())
        body.setStyleSheet("color:#334155; font-size:10px; background:transparent;")
        body.setWordWrap(True)
        body.setMaximumWidth(320)
        lay.addWidget(body)

        pop.adjustSize()
        pos = self.mapToGlobal(QPoint(0, self.height() + 4))
        pop.move(pos)
        pop.show()
        self._popup = pop


class ConvertibleUnitInput(QFrame):
    """Mistake-proof input widget with live unit toggle, Example hint, range validation & (i) popover.

    Supported kinds:
      - 'height'  : ft & in (two spinboxes) <-> cm (stored internally as cm)
      - 'weight'  : kg <-> lb (stored internally as kg)
      - 'temp'    : °C <-> °F (stored internally as °C)
      - 'glucose' : mg/dL <-> mmol/L (stored internally as mg/dL)
    """

    valueChanged = Signal(float)  # Always emits canonical SI / base value

    _SPECS = {
        "height":  ("Height", "ft & in", "cm", 120.0, 220.0, "Example: 5 ft 4 in (typical: 4 ft 6 in – 6 ft 6 in)"),
        "weight":  ("Weight", "kg", "lb", 30.0, 220.0, "Example: 62 kg or 136 lb (typical adult: 40–130 kg)"),
        "temp":    ("Skin / Basal Temp", "°C", "°F", 34.0, 41.0, "Example: 36.5 °C or 97.7 °F (normal: 36.1–36.9 °C)"),
        "glucose": ("Fasting Glucose", "mg/dL", "mmol/L", 45.0, 400.0, "Example: 90 mg/dL or 5.0 mmol/L (healthy: 70–99 mg/dL)"),
    }

    def __init__(
        self,
        kind: str,
        initial_base_value: float,
        label: Optional[str] = None,
        initial_unit: Optional[str] = None,
        info_title: Optional[str] = None,
        what_it_is: str = "",
        what_it_changes: str = "",
        how_calculated: str = "",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        if kind not in self._SPECS:
            raise ValueError(f"Unsupported unit kind: {kind}")
        self.kind = kind
        default_label, u1, u2, min_b, max_b, example = self._SPECS[kind]
        self._min_base = min_b
        self._max_base = max_b
        self._base_value = float(initial_base_value)
        self._unit_a_label = u1
        self._unit_b_label = u2
        self._using_unit_a = True if initial_unit in (None, "ft_in", "kg", "c", "mg_dl", u1) else False
        self._syncing = False

        self.setStyleSheet("background:transparent; border:none;")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        # Header row: Label + Segmented Unit Toggle + (i) Button
        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        self.lbl = QLabel(label or default_label)
        self.lbl.setStyleSheet("color:#0F172A; font-weight:700; font-size:11px;")
        hdr.addWidget(self.lbl)
        hdr.addStretch()

        self.btn_u1 = QPushButton(u1)
        self.btn_u2 = QPushButton(u2)
        for b in (self.btn_u1, self.btn_u2):
            b.setCheckable(True)
            b.setFixedHeight(22)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_u1.clicked.connect(lambda: self.set_unit_mode(True))
        self.btn_u2.clicked.connect(lambda: self.set_unit_mode(False))
        hdr.addWidget(self.btn_u1)
        hdr.addWidget(self.btn_u2)

        self.info_btn = InfoPopoverButton(
            title=info_title or f"How {label or default_label} Affects Calculations",
            what_it_is=what_it_is or f"Your {default_label.lower()} measurement in convertible units.",
            what_it_changes=what_it_changes or "Updates your personal physiological baseline and risk weighting.",
            how_calculated=how_calculated or "Stored in SI units internally; auto-converts with zero rounding drift.",
        )
        hdr.addWidget(self.info_btn)
        root.addLayout(hdr)

        # Input row
        inp_row = QHBoxLayout()
        inp_row.setSpacing(8)
        self.spin_ft = QSpinBox()
        self.spin_ft.setRange(3, 8)
        self.spin_ft.setSuffix(" ft")
        self.spin_in = QDoubleSpinBox()
        self.spin_in.setRange(0.0, 11.9)
        self.spin_in.setDecimals(1)
        self.spin_in.setSingleStep(0.5)
        self.spin_in.setSuffix(" in")

        self.spin_single = QDoubleSpinBox()
        self.spin_single.setDecimals(1 if kind in ("height", "weight") else 2)
        self.spin_single.setRange(0.0, 1000.0)

        self.converted_preview = QLabel("")
        self.converted_preview.setStyleSheet("color:#0F766E; font-size:10px; font-weight:600;")

        inp_row.addWidget(self.spin_ft)
        inp_row.addWidget(self.spin_in)
        inp_row.addWidget(self.spin_single)
        inp_row.addWidget(self.converted_preview)
        inp_row.addStretch()
        root.addLayout(inp_row)

        # Example & validation helper line
        self.helper_lbl = QLabel(example)
        self.helper_lbl.setStyleSheet("color:#64748B; font-size:10px;")
        self.helper_lbl.setWordWrap(True)
        root.addWidget(self.helper_lbl)
        self._default_example = example

        self.spin_ft.valueChanged.connect(self._on_widget_edited)
        self.spin_in.valueChanged.connect(self._on_widget_edited)
        self.spin_single.valueChanged.connect(self._on_widget_edited)

        self._refresh_ui()

    def base_value(self) -> float:
        """Return canonical SI/base value (cm, kg, °C, or mg/dL)."""
        return round(self._base_value, 2)

    def set_base_value(self, val: float) -> None:
        self._base_value = float(val)
        self._refresh_ui()

    def set_unit_mode(self, use_unit_a: bool) -> None:
        if self._using_unit_a == bool(use_unit_a):
            return
        self._using_unit_a = bool(use_unit_a)
        self._refresh_ui()

    def is_valid(self) -> bool:
        return self._min_base <= self._base_value <= self._max_base

    def _style_toggle(self):
        active_ss = (
            "background:#0D9488; color:#FFFFFF; border:1px solid #0D9488;"
            "border-radius:6px; padding:2px 8px; font-weight:700; font-size:10px;"
        )
        idle_ss = (
            "background:#F1F5F9; color:#475569; border:1px solid #CBD5E1;"
            "border-radius:6px; padding:2px 8px; font-weight:600; font-size:10px;"
        )
        self.btn_u1.setChecked(self._using_unit_a)
        self.btn_u2.setChecked(not self._using_unit_a)
        self.btn_u1.setStyleSheet(active_ss if self._using_unit_a else idle_ss)
        self.btn_u2.setStyleSheet(idle_ss if self._using_unit_a else active_ss)

    def _refresh_ui(self):
        self._syncing = True
        self._style_toggle()
        if self.kind == "height":
            self.spin_ft.setVisible(self._using_unit_a)
            self.spin_in.setVisible(self._using_unit_a)
            self.spin_single.setVisible(not self._using_unit_a)
            ft, inch = cm_to_ft_in(self._base_value)
            if self._using_unit_a:
                self.spin_ft.setValue(ft)
                self.spin_in.setValue(inch)
                self.converted_preview.setText(f"= {self._base_value:.1f} cm")
            else:
                self.spin_single.setSuffix(" cm")
                self.spin_single.setValue(self._base_value)
                self.converted_preview.setText(f"= {ft} ft {inch:g} in")
        else:
            self.spin_ft.setVisible(False)
            self.spin_in.setVisible(False)
            self.spin_single.setVisible(True)
            if self.kind == "weight":
                if self._using_unit_a:
                    self.spin_single.setSuffix(" kg")
                    self.spin_single.setValue(self._base_value)
                    self.converted_preview.setText(f"= {kg_to_lb(self._base_value):.1f} lb")
                else:
                    self.spin_single.setSuffix(" lb")
                    self.spin_single.setValue(kg_to_lb(self._base_value))
                    self.converted_preview.setText(f"= {self._base_value:.1f} kg")
            elif self.kind == "temp":
                if self._using_unit_a:
                    self.spin_single.setSuffix(" °C")
                    self.spin_single.setValue(self._base_value)
                    self.converted_preview.setText(f"= {c_to_f(self._base_value):.1f} °F")
                else:
                    self.spin_single.setSuffix(" °F")
                    self.spin_single.setValue(c_to_f(self._base_value))
                    self.converted_preview.setText(f"= {self._base_value:.1f} °C")
            elif self.kind == "glucose":
                if self._using_unit_a:
                    self.spin_single.setSuffix(" mg/dL")
                    self.spin_single.setValue(self._base_value)
                    self.converted_preview.setText(f"= {mgdl_to_mmoll(self._base_value):.2f} mmol/L")
                else:
                    self.spin_single.setSuffix(" mmol/L")
                    self.spin_single.setValue(mgdl_to_mmoll(self._base_value))
                    self.converted_preview.setText(f"= {self._base_value:.0f} mg/dL")

        if self.is_valid():
            self.helper_lbl.setText(self._default_example)
            self.helper_lbl.setStyleSheet("color:#64748B; font-size:10px;")
        else:
            self.helper_lbl.setText(
                f"Check input — expected range {self._min_base:g}–{self._max_base:g} ({self._default_example})"
            )
            self.helper_lbl.setStyleSheet("color:#DC2626; font-size:10px; font-weight:700;")
        self._syncing = False

    def _on_widget_edited(self):
        if self._syncing:
            return
        if self.kind == "height":
            if self._using_unit_a:
                self._base_value = ft_in_to_cm(self.spin_ft.value(), self.spin_in.value())
            else:
                self._base_value = float(self.spin_single.value())
        elif self.kind == "weight":
            self._base_value = float(self.spin_single.value()) if self._using_unit_a else lb_to_kg(self.spin_single.value())
        elif self.kind == "temp":
            self._base_value = float(self.spin_single.value()) if self._using_unit_a else f_to_c(self.spin_single.value())
        elif self.kind == "glucose":
            self._base_value = float(self.spin_single.value()) if self._using_unit_a else mmoll_to_mgdl(self.spin_single.value())
        self._refresh_ui()
        self.valueChanged.emit(self.base_value())


class AccuracyTimingBanner(QFrame):
    """Explicit accuracy-first minimum analysis / longitudinal window banner."""

    def __init__(
        self,
        title: str,
        detail: str,
        progress_pct: float = 100.0,
        is_preliminary: bool = False,
        dark_mode: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._dark = dark_mode
        self.setObjectName("accuracyBanner")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(12)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.detail_lbl = QLabel(detail)
        self.detail_lbl.setWordWrap(True)
        col.addWidget(self.title_lbl)
        col.addWidget(self.detail_lbl)
        lay.addLayout(col, 1)

        self.pct_lbl = QLabel(f"{int(round(progress_pct))}%")
        lay.addWidget(self.pct_lbl)
        self.set_state(title, detail, progress_pct, is_preliminary)

    def set_state(self, title: str, detail: str, progress_pct: float, is_preliminary: bool = False):
        self.title_lbl.setText(title)
        self.detail_lbl.setText(detail)
        pct = max(0.0, min(100.0, float(progress_pct)))
        self.pct_lbl.setText(f"{int(round(pct))}%")
        if self._dark:
            if is_preliminary:
                self.setStyleSheet("QFrame#accuracyBanner { background:#2D1E08; border:1px solid #B45309; border-radius:10px; }")
                self.title_lbl.setStyleSheet("color:#FCD34D; font-weight:800; font-size:11px; background:transparent;")
                self.detail_lbl.setStyleSheet("color:#FDE68A; font-size:10px; background:transparent;")
                self.pct_lbl.setStyleSheet("color:#FBBF24; font-weight:800; font-size:12px; background:transparent;")
            else:
                self.setStyleSheet("QFrame#accuracyBanner { background:#0F2929; border:1px solid #0D9488; border-radius:10px; }")
                self.title_lbl.setStyleSheet("color:#5EEAD4; font-weight:800; font-size:11px; background:transparent;")
                self.detail_lbl.setStyleSheet("color:#CBD5E1; font-size:10px; background:transparent;")
                self.pct_lbl.setStyleSheet("color:#2DD4BF; font-weight:800; font-size:12px; background:transparent;")
            return
        if is_preliminary:
            self.setStyleSheet(
                "QFrame#accuracyBanner { background:#FEF3C7; border:1px solid #D97706; border-radius:10px; }"
            )
            self.title_lbl.setStyleSheet("color:#92400E; font-weight:800; font-size:11px; background:transparent;")
            self.detail_lbl.setStyleSheet("color:#78350F; font-size:10px; background:transparent;")
            self.pct_lbl.setStyleSheet("color:#92400E; font-weight:800; font-size:12px; background:transparent;")
        else:
            self.setStyleSheet(
                "QFrame#accuracyBanner { background:#F0FDFA; border:1px solid #5EEAD4; border-radius:10px; }"
            )
            self.title_lbl.setStyleSheet("color:#0F766E; font-weight:800; font-size:11px; background:transparent;")
            self.detail_lbl.setStyleSheet("color:#475569; font-size:10px; background:transparent;")
            self.pct_lbl.setStyleSheet("color:#0D9488; font-weight:800; font-size:12px; background:transparent;")


class ComparativeTrendChart(QWidget):
    """Clean, uncluttered comparative line chart with Healthy Reference Band & Day 10 threshold."""

    def __init__(
        self,
        title: str,
        subtitle: str = "",
        y_min: float = 0.0,
        y_max: float = 100.0,
        healthy_band: Optional[Tuple[float, float, str]] = None,
        threshold_index: Optional[int] = None,
        threshold_label: str = "Day 10: Min Window for Accuracy",
        takeaway: str = "",
        dark_mode: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.title = title
        self.subtitle = subtitle
        self.y_min = float(y_min)
        self.y_max = float(y_max)
        self.healthy_band = healthy_band
        self.threshold_index = threshold_index
        self.threshold_label = threshold_label
        self.takeaway = takeaway
        self.dark_mode = dark_mode
        self.x_labels: List[str] = []
        self.series: List[Tuple[str, str, bool, List[float]]] = []
        self.setMinimumHeight(250)

    def set_data(
        self,
        x_labels: List[str],
        series: List[Tuple[str, str, bool, List[float]]],
        takeaway: Optional[str] = None,
        threshold_index: Optional[int] = None,
    ):
        self.x_labels = list(x_labels)
        self.series = list(series)
        if takeaway is not None:
            self.takeaway = takeaway
        if threshold_index is not None:
            self.threshold_index = threshold_index
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)

        c_bg = QColor("#111827") if self.dark_mode else QColor("#FFFFFF")
        c_border = QColor("#1E293B") if self.dark_mode else QColor("#E2E8F0")
        c_title = QColor("#F8FAFC") if self.dark_mode else QColor("#0F172A")
        c_muted = QColor("#94A3B8") if self.dark_mode else QColor("#64748B")
        c_legend = QColor("#CBD5E1") if self.dark_mode else QColor("#475569")
        c_grid = QColor("#1E293B") if self.dark_mode else QColor("#E2E8F0")
        c_band = QColor(20, 184, 166, 32) if self.dark_mode else QColor(13, 148, 136, 26)
        c_band_txt = QColor("#5EEAD4") if self.dark_mode else QColor("#0F766E")

        path_bg = QPainterPath()
        path_bg.addRoundedRect(rect, 12, 12)
        p.fillPath(path_bg, c_bg)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(c_border, 1.0))
        p.drawPath(path_bg)

        p.setFont(QFont("Inter", 11, QFont.Weight.Bold))
        p.setPen(c_title)
        p.drawText(QRectF(16, 10, rect.width() - 32, 20), Qt.AlignmentFlag.AlignLeft, self.title)

        p.setFont(QFont("Inter", 8))
        p.setPen(c_muted)
        p.drawText(QRectF(16, 30, rect.width() - 32, 16), Qt.AlignmentFlag.AlignLeft, self.subtitle)

        # Legend row
        lx = 16.0
        ly = 48.0
        p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
        fm = QFontMetrics(p.font())
        for label, color_hex, dashed, _vals in self.series:
            tw = fm.horizontalAdvance(label)
            p.setPen(QPen(QColor(color_hex), 2.2, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine))
            p.drawLine(QPointF(lx, ly + 7), QPointF(lx + 14, ly + 7))
            p.setPen(c_legend)
            p.drawText(QRectF(lx + 18, ly, tw + 6, 15), Qt.AlignmentFlag.AlignLeft, label)
            lx += tw + 34

        bot_pad = 44 if self.takeaway else 24
        plot = QRectF(42, 68, rect.width() - 60, max(40, rect.height() - 68 - bot_pad))

        # Horizontal dotted grid
        p.setFont(QFont("Inter", 8))
        for i in range(5):
            frac = i / 4.0
            gy = plot.bottom() - frac * plot.height()
            val = self.y_min + frac * (self.y_max - self.y_min)
            p.setPen(QPen(c_grid, 1.0, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(plot.left(), gy), QPointF(plot.right(), gy))
            p.setPen(c_muted)
            p.drawText(QRectF(4, gy - 7, 34, 14), Qt.AlignmentFlag.AlignRight, f"{val:.0f}")

        # Healthy Band
        span = max(1e-6, self.y_max - self.y_min)
        if self.healthy_band:
            lo, hi, b_lbl = self.healthy_band
            y_hi = plot.bottom() - ((hi - self.y_min) / span) * plot.height()
            y_lo = plot.bottom() - ((lo - self.y_min) / span) * plot.height()
            p.fillRect(QRectF(plot.left(), y_hi, plot.width(), max(3.0, y_lo - y_hi)), c_band)
            p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
            p.setPen(c_band_txt)
            p.drawText(QRectF(plot.left() + 6, y_hi + 2, 240, 14), Qt.AlignmentFlag.AlignLeft, b_lbl)

        # Day 10 vertical threshold
        if self.threshold_index is not None and len(self.x_labels) > 1:
            vx = plot.left() + (self.threshold_index / (len(self.x_labels) - 1)) * plot.width()
            p.setPen(QPen(QColor("#F59E0B"), 1.8, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(vx, plot.top()), QPointF(vx, plot.bottom()))
            badge = QRectF(min(vx - 85, plot.right() - 180), plot.top(), 175, 16)
            bp = QPainterPath()
            bp.addRoundedRect(badge, 4, 4)
            p.fillPath(bp, QColor("#451A03") if self.dark_mode else QColor("#FEF3C7"))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#F59E0B"), 1.0))
            p.drawPath(bp)
            p.setFont(QFont("Inter", 7, QFont.Weight.Bold))
            p.setPen(QColor("#FDE68A") if self.dark_mode else QColor("#92400E"))
            p.drawText(badge, Qt.AlignmentFlag.AlignCenter, self.threshold_label)

        # Series curves
        for _label, color_hex, dashed, vals in self.series:
            if len(vals) < 2:
                continue
            pts = [
                QPointF(
                    plot.left() + (i / (len(vals) - 1)) * plot.width(),
                    plot.bottom() - ((v - self.y_min) / span) * plot.height(),
                )
                for i, v in enumerate(vals)
            ]
            curve = QPainterPath()
            curve.moveTo(pts[0])
            for pt in pts[1:]:
                curve.lineTo(pt)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(color_hex), 2.2, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine))
            p.drawPath(curve)

        # X labels
        if self.x_labels:
            p.setFont(QFont("Inter", 8))
            p.setPen(c_muted)
            step = max(1, len(self.x_labels) // 7)
            for i in range(0, len(self.x_labels), step):
                px = plot.left() + (i / max(1, len(self.x_labels) - 1)) * plot.width()
                p.drawText(QRectF(px - 24, plot.bottom() + 3, 48, 14), Qt.AlignmentFlag.AlignCenter, self.x_labels[i])

        if self.takeaway:
            tb = QRectF(14, rect.bottom() - 28, rect.width() - 28, 22)
            tpath = QPainterPath()
            tpath.addRoundedRect(tb, 6, 6)
            p.fillPath(tpath, QColor("#0F2929") if self.dark_mode else QColor("#F0FDFA"))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#0D9488") if self.dark_mode else QColor("#5EEAD4"), 0.8))
            p.drawPath(tpath)
            p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
            p.setPen(QColor("#5EEAD4") if self.dark_mode else QColor("#0F766E"))
            p.drawText(QRectF(tb.x() + 8, tb.y(), tb.width() - 16, tb.height()), Qt.AlignmentFlag.AlignVCenter, self.takeaway)


class MultiTrackPCODTimelineWidget(QWidget):
    """4-track synchronized 14-day PCOD timeline with Day 10 vertical threshold (Dark Mode)."""

    def __init__(self, days_logged: int = 14, dark_mode: bool = True, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.days_logged = max(1, int(days_logged))
        self.dark_mode = dark_mode
        self.setMinimumHeight(310)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()

        c_bg = QColor("#111827") if self.dark_mode else QColor("#FFFFFF")
        c_track = QColor("#0F172A") if self.dark_mode else QColor("#F1F5F9")
        c_border = QColor("#1E293B") if self.dark_mode else QColor("#E2E8F0")
        c_txt = QColor("#E2E8F0") if self.dark_mode else QColor("#0F172A")
        c_muted = QColor("#94A3B8") if self.dark_mode else QColor("#64748B")
        c_teal = QColor("#14B8A6")

        p.fillRect(0, 0, w, h, c_bg)

        left_lbl_w = 132.0
        top_pad = 44.0
        bot_pad = 24.0
        plot_x = left_lbl_w
        plot_w = max(120.0, w - plot_x - 16.0)
        n_days = 14

        # Header + Day 1..14 axis
        p.setFont(QFont("Inter", 9, QFont.Weight.Bold))
        p.setPen(c_txt)
        p.drawText(QRectF(4, 4, 260, 18), Qt.AlignmentFlag.AlignLeft, "Minimum 10-Day Longitudinal Timeline")

        p.setFont(QFont("Inter", 8))
        p.setPen(c_muted)
        for i in range(n_days):
            dx = plot_x + (i / (n_days - 1)) * plot_w
            p.drawText(QRectF(dx - 18, 22, 36, 16), Qt.AlignmentFlag.AlignCenter, f"Day {i+1}")
            p.drawText(QRectF(dx - 18, h - 18, 36, 16), Qt.AlignmentFlag.AlignCenter, f"Day {i+1}")

        tracks = [
            ("BBT\nThermal Shift", [0.42, 0.30, 0.38, 0.44, 0.50, 0.48, 0.72, 0.66, 0.78, 0.80, 0.79, 0.80, 0.68, 0.74], "dots"),
            ("HRV Autonomic\nBalance", [0.45, 0.62, 0.54, 0.60, 0.42, 0.56, 0.48, 0.58, 0.35, 0.42, 0.38, 0.44, 0.40, 0.42], "wave"),
            ("Cycle\nIrregularity", [0.10, 0.10, 0.10, 0.10, 0.85, 0.12, 0.82, 0.80, 0.12, 0.84, 0.10, 0.10, 0.10, 0.10], "pulse"),
            ("Androgen /\nMetabolic Index", [0.22, 0.26, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60, 0.70, 0.82, 0.76, 0.70, 0.64, 0.58], "area"),
        ]

        usable_h = max(120.0, h - top_pad - bot_pad)
        gap = 8.0
        th = (usable_h - gap * 3) / 4.0

        for idx, (label, vals, style) in enumerate(tracks):
            ty = top_pad + idx * (th + gap)
            trect = QRectF(plot_x, ty, plot_w, th)
            p.fillRect(trect, c_track)
            p.setPen(QPen(c_border, 0.8))
            p.drawRect(trect)

            # Vertical day gridlines
            for d in range(n_days):
                gx = plot_x + (d / (n_days - 1)) * plot_w
                p.setPen(QPen(c_border, 0.5))
                p.drawLine(QPointF(gx, ty), QPointF(gx, ty + th))

            # Left track label
            p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
            p.setPen(c_txt)
            p.drawText(QRectF(4, ty, left_lbl_w - 10, th), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)

            # Plot values up to min(days_logged, 14)
            vis_n = max(2, min(n_days, self.days_logged))
            pts = [
                QPointF(
                    plot_x + (i / (n_days - 1)) * plot_w,
                    ty + th - 6.0 - vals[i] * (th - 12.0),
                )
                for i in range(vis_n)
            ]
            curve = QPainterPath()
            curve.moveTo(pts[0])
            for pt in pts[1:]:
                curve.lineTo(pt)

            if style == "area":
                fill_p = QPainterPath(curve)
                fill_p.lineTo(pts[-1].x(), ty + th)
                fill_p.lineTo(pts[0].x(), ty + th)
                fill_p.closeSubpath()
                p.fillPath(fill_p, QColor(20, 184, 166, 55))

            col = QColor("#818CF8") if style == "pulse" else c_teal
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(col, 2.0))
            p.drawPath(curve)

            if style == "dots":
                p.setBrush(QBrush(c_teal))
                p.setPen(Qt.PenStyle.NoPen)
                for pt in pts:
                    p.drawEllipse(pt, 3.0, 3.0)
                p.setBrush(Qt.BrushStyle.NoBrush)

        # Vertical dashed Day 10 threshold across ALL 4 tracks
        d10_x = plot_x + (9.0 / (n_days - 1)) * plot_w
        p.setPen(QPen(QColor("#F59E0B"), 1.8, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(d10_x, top_pad - 4), QPointF(d10_x, top_pad + usable_h + 2))

        badge = QRectF(min(d10_x - 110, w - 235), 2, 228, 18)
        bp = QPainterPath()
        bp.addRoundedRect(badge, 4, 4)
        p.fillPath(bp, QColor("#451A03") if self.dark_mode else QColor("#FEF3C7"))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#F59E0B"), 1.0))
        p.drawPath(bp)
        p.setFont(QFont("Inter", 7, QFont.Weight.Bold))
        p.setPen(QColor("#FDE68A") if self.dark_mode else QColor("#92400E"))
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, "Day 10: Min Data Window for Accurate PCOD")


def strip_widget_emojis(root) -> int:
    """Remove emoji glyphs from every label, button and tab title under ``root``.

    Pure presentation helper: it never touches data, only visible text.
    """
    from PySide6.QtWidgets import QLabel, QPushButton, QTabWidget, QToolButton, QCheckBox, QGroupBox
    changed = 0
    for w in root.findChildren(QLabel) + root.findChildren(QPushButton) + root.findChildren(QToolButton) + root.findChildren(QCheckBox):
        try:
            t = w.text()
        except Exception:
            continue
        if not t:
            continue
        s = strip_emojis(t)
        if s != t:
            w.setText(s)
            changed += 1
    for g in root.findChildren(QGroupBox):
        t = g.title()
        s = strip_emojis(t)
        if s != t:
            g.setTitle(s)
            changed += 1
    for tw in root.findChildren(QTabWidget):
        for i in range(tw.count()):
            t = tw.tabText(i)
            s = strip_emojis(t)
            if s != t:
                tw.setTabText(i, s)
                changed += 1
    return changed
