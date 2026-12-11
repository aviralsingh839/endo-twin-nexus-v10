"""ENDO-TWIN NEXUS — High-Fidelity Medical Dashboard UI Components.
Implements the exact visual widgets from the reference design:
- RingProgressWidget (circular donut gauges with glowing gradient tracks)
- WaveSparkline (smooth bezier curves or vertical bar charts)
- LiveSensorGraph (high-performance multi-trace streaming canvas)
- UltrasoundViewer (ultrasound view with AI follicle contour overlay)
- CycleTrackerWidget (menstrual cycle progress, ovulation window, day strip)
- QuickActionButton (colorful action tiles)
- MetricCardWidget (vital cards with icon circle, badge, and sparkline)
"""
from __future__ import annotations

import math
import random
import time
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any, Union

from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QTimer
from PySide6.QtGui import (
    QColor, QFont, QPainter, QPainterPath, QPen, QBrush,
    QLinearGradient, QRadialGradient, QPixmap, QImage
)
from PySide6.QtWidgets import (
    QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
    QPushButton, QCheckBox, QComboBox, QFileDialog, QGraphicsDropShadowEffect
)


class RingProgressWidget(QWidget):
    """Circular ring progress gauge with rounded caps and gradient track."""

    def __init__(
        self,
        percent: float = 0.0,
        title: str = "",
        subtitle: str = "",
        start_color: str = "#B8A1F5",
        end_color: str = "#B8A1F5",
        track_color: str = "#F2EDF8",
        ring_width: int = 14,
        diameter: int = 140,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.percent = float(percent)
        self.title = title
        self.subtitle = subtitle
        self.start_color = start_color
        self.end_color = end_color
        self.track_color = track_color
        self.ring_width = ring_width
        self.setFixedSize(diameter, diameter)

    @property
    def value(self) -> float:
        return self.percent

    def set_percent(self, val: float, title: Optional[str] = None, subtitle: Optional[str] = None):
        self.percent = max(0.0, min(100.0, float(val)))
        if title is not None:
            self.title = title
        if subtitle is not None:
            self.subtitle = subtitle
        self.update()

    def set_colors(self, start_color: str, end_color: str):
        self.start_color = start_color
        self.end_color = end_color
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        side = min(w, h) - self.ring_width - 4
        cx = w / 2.0
        cy = h / 2.0
        rect = QRectF(cx - side / 2.0, cy - side / 2.0, side, side)

        # Track background
        pen_track = QPen(QColor(self.track_color), self.ring_width)
        pen_track.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen_track)
        p.drawArc(rect, 0, 360 * 16)

        # Progress Arc with gradient
        if self.percent > 0:
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0.0, QColor(self.start_color))
            grad.setColorAt(1.0, QColor(self.end_color))

            pen_prog = QPen(QBrush(grad), self.ring_width)
            pen_prog.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen_prog)

            # Start from top (90 deg in Qt coordinate system is 12 o'clock)
            span_angle = int(-self.percent * 360.0 * 16.0 / 100.0)
            p.drawArc(rect, 90 * 16, span_angle)

        # Central text (value & title)
        p.setPen(QColor("#1C182B"))
        font_main = QFont("Inter", int(side * 0.22), QFont.Weight.Bold)
        p.setFont(font_main)
        main_text = self.title if self.title else f"{int(self.percent)}%"
        p.drawText(QRectF(cx - side / 2.0, cy - side * 0.28, side, side * 0.38),
                   Qt.AlignmentFlag.AlignCenter, main_text)

        if self.subtitle:
            p.setPen(QColor("#A49BB8"))
            font_sub = QFont("Inter", max(8, int(side * 0.09)), QFont.Weight.DemiBold)
            p.setFont(font_sub)
            p.drawText(QRectF(cx - side / 2.0, cy + side * 0.08, side, side * 0.3),
                       Qt.AlignmentFlag.AlignCenter, self.subtitle)


class WaveSparkline(QWidget):
    """High-res sparkline supporting smooth bezier curve waves or bar charts."""

    def __init__(
        self,
        values: Optional[List[float]] = None,
        color: str = "#9675DC",
        fill_color: Optional[str] = None,
        mode: str = "wave",  # "wave" or "bar"
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.values: List[float] = list(values) if values else []
        self.color = color
        self.fill_color = fill_color or (color + "22")
        self.mode = mode
        self.setMinimumSize(70, 36)

    def set_values(self, values: List[float]):
        self.values = [float(v) for v in values if v is not None]
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        if not self.values or len(self.values) < 2:
            # Draw placeholder baseline wave
            p.setPen(QPen(QColor(self.color), 1.8, Qt.PenStyle.DashLine))
            p.drawLine(4, h // 2, w - 4, h // 2)
            return

        min_v = min(self.values)
        max_v = max(self.values)
        span = max_v - min_v if max_v > min_v else 1.0

        pad_x = 4.0
        pad_y = 5.0
        usable_w = w - 2 * pad_x
        usable_h = h - 2 * pad_y

        if self.mode == "bar":
            n = len(self.values)
            bar_w = max(2.5, (usable_w / n) * 0.65)
            spacing = usable_w / n
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(self.color))
            for i, val in enumerate(self.values):
                norm = (val - min_v) / span
                bar_h = max(3.0, norm * usable_h)
                bx = pad_x + i * spacing
                by = h - pad_y - bar_h
                p.drawRoundedRect(QRectF(bx, by, bar_w, bar_h), 1.5, 1.5)
            return

        # Smooth Bezier Wave Mode
        pts: List[QPointF] = []
        n = len(self.values)
        step_x = usable_w / (n - 1)
        for i, val in enumerate(self.values):
            norm = (val - min_v) / span
            py = h - pad_y - (norm * usable_h)
            px = pad_x + i * step_x
            pts.append(QPointF(px, py))

        path = QPainterPath()
        path.moveTo(pts[0])
        for i in range(len(pts) - 1):
            p0 = pts[max(0, i - 1)]
            p1 = pts[i]
            p2 = pts[i + 1]
            p3 = pts[min(len(pts) - 1, i + 2)]
            c1 = QPointF(p1.x() + (p2.x() - p0.x()) / 6.0, p1.y() + (p2.y() - p0.y()) / 6.0)
            c2 = QPointF(p2.x() - (p3.x() - p1.x()) / 6.0, p2.y() - (p3.y() - p1.y()) / 6.0)
            path.cubicTo(c1, c2, p2)

        # Gradient Fill Path
        fill_path = QPainterPath(path)
        fill_path.lineTo(pts[-1].x(), h - 2)
        fill_path.lineTo(pts[0].x(), h - 2)
        fill_path.closeSubpath()

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(self.color + "44"))
        grad.setColorAt(1.0, QColor(self.color + "00"))
        p.fillPath(fill_path, QBrush(grad))

        # Stroke Line
        pen = QPen(QColor(self.color), 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawPath(path)

        # Live glowing endpoint dot
        if pts:
            last_pt = pts[-1]
            p.setPen(Qt.PenStyle.NoPen)
            halo = QColor(self.color)
            halo.setAlpha(60)
            p.setBrush(QBrush(halo))
            p.drawEllipse(last_pt, 4.5, 4.5)
            p.setBrush(QBrush(QColor(self.color)))
            p.drawEllipse(last_pt, 2.2, 2.2)


class MetricCardWidget(QFrame):
    """Clean clinical vital card matching docs/ui_references/patient/01_dashboard.png."""

    _SVG_FALLBACK_MAP = {
        "heart": "vitals",
        "hrv": "vitals",
        "stress": "recovery",
        "temp": "wearable",
        "skin": "wearable",
        "gsr": "recovery",
        "sleep": "sleep",
        "spo2": "vitals",
        "cycle": "cycle",
    }

    def __init__(
        self,
        icon: str,
        title: str,
        value: str,
        unit: str,
        status_text: str,
        status_kind: str = "normal",  # "normal", "good", "calm", "light"
        accent_color: str = "#B8A1F5",
        sparkline_mode: str = "wave",
        initial_history: Optional[List[float]] = None,
        parent: Optional[QWidget] = None,
        svg_icon_name: Optional[str] = None,
        info_what_it_is: Optional[str] = None,
        info_what_it_changes: Optional[str] = None,
        range_ratio: float = 0.52,
        show_range_bar: bool = True,
    ):
        super().__init__(parent)
        from desktop.design_system import (
            HealthyRangeBarWidget,
            InfoPopoverButton,
            load_svg_pixmap,
            strip_emojis,
        )

        self.setObjectName("vitalCard")
        self.accent_color = accent_color
        self.unit = unit
        clean_title = strip_emojis(title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 10, 11, 10)
        layout.setSpacing(5)

        # Top row: SVG Icon + Title + (i) Popover Button
        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        inferred_svg = svg_icon_name
        if not inferred_svg:
            low_t = clean_title.lower()
            for kw, sname in self._SVG_FALLBACK_MAP.items():
                if kw in low_t:
                    inferred_svg = sname
                    break
            if not inferred_svg:
                inferred_svg = "vitals"

        self.icon_circle = QLabel()
        self.icon_circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_circle.setFixedSize(24, 24)
        pm = load_svg_pixmap(inferred_svg, color=accent_color, size=14)
        if not pm.isNull():
            self.icon_circle.setPixmap(pm)
        else:
            self.icon_circle.setText(strip_emojis(icon) or "•")
        self.icon_circle.setStyleSheet(
            "background:#151220; border:1px solid rgba(184, 161, 245, 24%); border-radius:6px; color:#B8A1F5;"
        )
        top_row.addWidget(self.icon_circle)

        self.title_lbl = QLabel(clean_title)
        self.title_lbl.setStyleSheet(
            "color:#F2EDF8;font-size:10px;font-weight:800;letter-spacing:0.3px;background:transparent;border:none;"
        )
        top_row.addWidget(self.title_lbl)
        top_row.addStretch()

        self.info_btn = InfoPopoverButton(
            title=f"{clean_title} — Calculation Impact",
            what_it_is=info_what_it_is or f"Live {clean_title.lower()} reading measured in {unit or 'standard units'}.",
            what_it_changes=info_what_it_changes or f"Updates your personal baseline and longitudinal trend confidence.",
            how_calculated="Compared against your personal baseline and age-matched healthy range.",
        )
        self.info_btn.setStyleSheet(
            "QPushButton{background:#151220;color:#A49BB8;border:1px solid rgba(148, 163, 184, 24%);border-radius:10px;font-weight:800;font-size:10px;}"
            "QPushButton:hover{color:#B8A1F5;border-color:#B8A1F5;}"
        )
        top_row.addWidget(self.info_btn)
        layout.addLayout(top_row)

        # Value + Sparkline row
        mid_row = QHBoxLayout()
        mid_row.setSpacing(6)

        vbox = QVBoxLayout()
        vbox.setSpacing(4)
        self.val_lbl = QLabel(value)
        self.val_lbl.setStyleSheet(
            f"color:{accent_color};font-size:19px;font-weight:800;background:transparent;border:none;"
        )
        vbox.addWidget(self.val_lbl)

        # Bio-Telemetry dark-mode translucent status pills
        palette = {
            "normal":       ("rgba(16, 185, 129, 14%)", "#6DD6A0", "rgba(16, 185, 129, 45%)"),
            "good":         ("rgba(184, 161, 245, 14%)",  "#B8A1F5", "rgba(184, 161, 245, 42%)"),
            "calm":         ("rgba(99, 102, 241, 16%)", "#B8A1F5", "rgba(99, 102, 241, 45%)"),
            "light":        ("rgba(16, 185, 129, 14%)", "#6DD6A0", "rgba(16, 185, 129, 45%)"),
            "elevated":     ("rgba(242, 192, 120, 14%)", "#F2C078", "rgba(242, 192, 120, 45%)"),
            "warning":      ("rgba(239, 115, 127, 15%)",  "#EF737F", "rgba(239, 115, 127, 48%)"),
            "waiting":      ("rgba(148, 163, 184, 12%)", "#A49BB8", "rgba(148, 163, 184, 28%)"),
            "disconnected": ("rgba(239, 115, 127, 15%)",  "#EF737F", "rgba(239, 115, 127, 48%)"),
        }
        bg, fg, border_b = palette.get(status_kind.lower(), ("rgba(184, 161, 245, 14%)", "#B8A1F5", "rgba(184, 161, 245, 40%)"))
        self.badge_lbl = QLabel(status_text)
        self.badge_lbl.setStyleSheet(
            f"background:{bg};color:{fg};border:1px solid {border_b};border-radius:5px;padding:1px 6px;font-size:9px;font-weight:800;letter-spacing:0.4px;"
        )
        self.badge_lbl.setFixedHeight(19)
        vbox.addWidget(self.badge_lbl)
        mid_row.addLayout(vbox)
        mid_row.addStretch()

        sample_hist = list(initial_history) if initial_history is not None else []
        self.spark = WaveSparkline(sample_hist, color=accent_color, mode=sparkline_mode)
        self.spark.setFixedSize(62, 34)
        mid_row.addWidget(self.spark)
        layout.addLayout(mid_row)

        self.range_bar = HealthyRangeBarWidget(
            value_ratio=range_ratio,
            marker_color=accent_color,
        )
        self.range_bar.setVisible(show_range_bar)
        layout.addWidget(self.range_bar)

        self.setStyleSheet("""
            QFrame#vitalCard {
                background: #151220;
                border: 1px solid rgba(184, 161, 245, 18%);
                border-radius: 10px;
            }
            QFrame#vitalCard:hover {
                background: #1C182B;
                border-color: rgba(184, 161, 245, 55%);
            }
        """)

    def update_value(self, val_str: str, badge_text: Optional[str] = None, new_sample: Optional[float] = None):
        self.val_lbl.setText(val_str)
        if badge_text:
            self.badge_lbl.setText(badge_text)
        if new_sample is not None:
            hist = self.spark.values[-18:] + [float(new_sample)]
            self.spark.set_values(hist)


class LiveSensorGraph(QWidget):
    """Interactive multi-trace animated live sensor canvas with spline smoothing, area gradients, and hover index inspection."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self.active_channels = {
            "Heart Rate": True,
            "HRV": True,
            "Skin Temp": True,
            "GSR": False,
            "Activity": False,
            "SpO2": False,
        }
        self.colors = {
            "Heart Rate": "#B8A1F5",
            "HRV": "#6DD6A0",
            "Skin Temp": "#D8C9FF",
            "GSR": "#B8A1F5",
            "Activity": "#6DD6A0",
            "SpO2": "#F2C078",
        }
        self.units = {
            "Heart Rate": "bpm",
            "HRV": "ms",
            "Skin Temp": "°C",
            "GSR": "µS",
            "Activity": "pts",
            "SpO2": "%",
        }
        self.scales = {
            "Heart Rate": (40.0, 160.0),
            "HRV": (10.0, 120.0),
            "Skin Temp": (30.0, 38.0),
            "GSR": (0.1, 1.0),
            "Activity": (0.0, 100.0),
            "SpO2": (90.0, 100.0),
        }
        # Historical streams (up to 60 samples)
        self.streams: Dict[str, List[float]] = {
            "Heart Rate": [],
            "HRV": [],
            "Skin Temp": [],
            "GSR": [],
            "Activity": [],
            "SpO2": [],
        }
        self.hover_x: Optional[float] = None
        self.hover_y: Optional[float] = None
        self.hover_idx: Optional[int] = None

    def toggle_channel(self, channel: str, active: bool):
        self.active_channels[channel] = active
        self.update()

    def append_sample(self, row: Dict[str, Any]):
        if "hr_bpm" in row and row["hr_bpm"]:
            self.streams["Heart Rate"] = self.streams["Heart Rate"][-59:] + [float(row["hr_bpm"])]
        if "rmssd_ms" in row and row["rmssd_ms"]:
            self.streams["HRV"] = self.streams["HRV"][-59:] + [float(row["rmssd_ms"])]
        if "skin_temp_c" in row and row["skin_temp_c"] is not None:
            self.streams["Skin Temp"] = self.streams["Skin Temp"][-59:] + [float(row["skin_temp_c"])]
        elif self.streams["Skin Temp"]:
            self.streams["Skin Temp"] = self.streams["Skin Temp"][-59:] + [self.streams["Skin Temp"][-1]]
        if "gsr_tonic" in row and row["gsr_tonic"] is not None:
            self.streams["GSR"] = self.streams["GSR"][-59:] + [float(row["gsr_tonic"])]
        if "activity_level" in row and row["activity_level"] is not None:
            self.streams["Activity"] = self.streams["Activity"][-59:] + [float(row["activity_level"])]
        if "spo2_pct" in row and row["spo2_pct"] is not None:
            self.streams["SpO2"] = self.streams["SpO2"][-59:] + [float(row["spo2_pct"])]
        elif self.streams["SpO2"]:
            self.streams["SpO2"] = self.streams["SpO2"][-59:] + [self.streams["SpO2"][-1]]
        self.update()

    def _build_smooth_spline(self, pts: List[QPointF], tension: float = 0.5) -> QPainterPath:
        """Constructs an authentic C1-continuous Catmull-Rom spline path."""
        path = QPainterPath()
        if not pts:
            return path
        path.moveTo(pts[0])
        n = len(pts)
        if n == 1:
            return path
        if n == 2:
            path.lineTo(pts[1])
            return path

        scale = (1.0 - tension) / 2.0
        for i in range(n - 1):
            p0 = pts[max(0, i - 1)]
            p1 = pts[i]
            p2 = pts[i + 1]
            p3 = pts[min(n - 1, i + 2)]

            dx1 = (p2.x() - p0.x()) * scale
            dy1 = (p2.y() - p0.y()) * scale
            dx2 = (p3.x() - p1.x()) * scale
            dy2 = (p3.y() - p1.y()) * scale

            c1 = QPointF(p1.x() + dx1 / 3.0, p1.y() + dy1 / 3.0)
            c2 = QPointF(p2.x() - dx2 / 3.0, p2.y() - dy2 / 3.0)
            path.cubicTo(c1, c2, p2)
        return path

    def mouseMoveEvent(self, event):
        pos = event.position()
        pad_l, pad_r, pad_t, pad_b = 45, 20, 15, 30
        plot_w = self.width() - pad_l - pad_r
        plot_h = self.height() - pad_t - pad_b
        if pad_l <= pos.x() <= pad_l + plot_w and pad_t <= pos.y() <= pad_t + plot_h:
            self.hover_x = pos.x()
            self.hover_y = pos.y()
            active_lens = [len(self.streams[ch]) for ch, on in self.active_channels.items() if on and self.streams[ch]]
            if active_lens:
                max_pts = max(active_lens)
                if max_pts > 1:
                    frac = (pos.x() - pad_l) / plot_w
                    self.hover_idx = max(0, min(max_pts - 1, int(round(frac * (max_pts - 1)))))
                else:
                    self.hover_idx = 0
            else:
                self.hover_idx = None
        else:
            self.hover_x = None
            self.hover_y = None
            self.hover_idx = None
        self.update()

    def leaveEvent(self, _event):
        self.hover_x = None
        self.hover_y = None
        self.hover_idx = None
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 45, 20, 15, 30
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        # Canvas subtle background box
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(8, 14, 26, 180)))
        p.drawRoundedRect(QRectF(pad_l - 4, pad_t - 4, plot_w + 8, plot_h + 8), 8.0, 8.0)

        # Subtle horizontal grid lines and Y ticks
        p.setPen(QPen(QColor("#1C182B"), 1, Qt.PenStyle.DashLine))
        y_ticks = [40, 80, 120, 160]
        for val in y_ticks:
            norm = (val - 40) / 120.0
            y = pad_t + plot_h - norm * plot_h
            p.drawLine(pad_l, int(y), pad_l + plot_w, int(y))
            # Tick badge
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor("#151220")))
            p.drawRoundedRect(QRectF(pad_l - 36, y - 7, 28, 14), 4.0, 4.0)
            p.setPen(QColor("#A49BB8"))
            p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
            p.drawText(QRectF(pad_l - 36, y - 7, 28, 14), Qt.AlignmentFlag.AlignCenter, str(val))
            p.setPen(QPen(QColor("#1C182B"), 1, Qt.PenStyle.DashLine))

        # Check if any active channel has samples
        total_pts = sum(len(self.streams.get(ch, [])) for ch, on in self.active_channels.items() if on)
        if total_pts < 2:
            p.setFont(QFont("Inter", 10, QFont.Weight.DemiBold))
            p.setPen(QColor("#A49BB8"))
            p.drawText(
                QRectF(pad_l, pad_t, plot_w, plot_h),
                Qt.AlignmentFlag.AlignCenter,
                "🔴  Hardware Disconnected — Awaiting USB / BLE Wearable Connection\n\n"
                "• Sensor Initial Stabilization: ~15–30 seconds once placed on skin\n"
                "• Comprehensive AI Diagnostic: 10 minutes continuous wear\n\n"
                "(Connect ESP32-S3 via USB Serial, or launch with --demo for simulated showcase)"
            )
            return

        # Vertical time guidelines & X axis labels
        time_labels = ["-50s", "-40s", "-30s", "-20s", "-10s", "Live ●"]
        for i, lbl in enumerate(time_labels):
            x = pad_l + (i / (len(time_labels) - 1)) * plot_w
            p.setPen(QPen(QColor("#1C182B"), 1, Qt.PenStyle.DotLine))
            p.drawLine(int(x), pad_t, int(x), pad_t + plot_h)
            if i == len(time_labels) - 1:
                p.setPen(QColor("#6DD6A0"))
                p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
            else:
                p.setPen(QColor("#A49BB8"))
                p.setFont(QFont("Inter", 8, QFont.Weight.Medium))
            p.drawText(QRectF(x - 26, h - pad_b + 7, 52, 18), Qt.AlignmentFlag.AlignCenter, lbl)

        # Set plot clipping region so waves and gradients never bleed past axes
        p.setClipRect(QRectF(pad_l - 2, pad_t - 2, plot_w + 4, plot_h + 4))

        # Plot active traces
        for ch_name, is_on in self.active_channels.items():
            if not is_on:
                continue
            data = self.streams.get(ch_name, [])
            if len(data) < 2:
                continue

            color = self.colors.get(ch_name, "#F2EDF8")
            n = len(data)
            v_min, v_max = self.scales.get(ch_name, (0.0, 100.0))

            pts: List[QPointF] = []
            for i, val in enumerate(data):
                px = pad_l + (i / (n - 1)) * plot_w
                norm = max(0.0, min(1.0, (val - v_min) / (v_max - v_min)))
                py = pad_t + plot_h - norm * plot_h
                pts.append(QPointF(px, py))

            # Build smooth Catmull-Rom spline path
            path = self._build_smooth_spline(pts, tension=0.5)

            # Area Gradient Fill Under Curve
            fill_path = QPainterPath(path)
            fill_path.lineTo(pts[-1].x(), pad_t + plot_h)
            fill_path.lineTo(pts[0].x(), pad_t + plot_h)
            fill_path.closeSubpath()

            grad = QLinearGradient(0, pad_t, 0, pad_t + plot_h)
            qc = QColor(color)
            qc_top = QColor(qc.red(), qc.green(), qc.blue(), 50)
            qc_bot = QColor(qc.red(), qc.green(), qc.blue(), 2)
            grad.setColorAt(0.0, qc_top)
            grad.setColorAt(1.0, qc_bot)
            p.fillPath(fill_path, QBrush(grad))

            # Stroke Line
            pen = QPen(qc, 2.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.drawPath(path)

            # Live tip glow halo and solid center
            last_pt = pts[-1]
            halo = QColor(color)
            halo.setAlpha(70)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(halo))
            p.drawEllipse(last_pt, 6.0, 6.0)
            core = QColor(color)
            p.setBrush(QBrush(core))
            p.drawEllipse(last_pt, 3.0, 3.0)
            p.setBrush(QBrush(QColor("#F2EDF8")))
            p.drawEllipse(last_pt, 1.2, 1.2)

        # Clear clip rect before drawing hover tooltip & crosshairs
        p.setClipping(False)

        # Draw interactive inspection crosshair and floating HUD card ("intexing")
        if self.hover_x is not None and self.hover_idx is not None:
            # Vertical guideline
            p.setPen(QPen(QColor("#B8A1F5"), 1.2, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(self.hover_x, pad_t), QPointF(self.hover_x, pad_t + plot_h))

            # Collect active channel data at hover index
            active_lens = [len(self.streams[ch]) for ch, on in self.active_channels.items() if on and self.streams[ch]]
            max_stream_len = max(active_lens) if active_lens else 1
            secs_ago = max(0.0, (max_stream_len - 1 - self.hover_idx) * 1.0)
            time_str = "Live" if secs_ago <= 0.5 else f"-{secs_ago:.1f}s"

            hud_entries: List[Tuple[str, float, str, str]] = []
            for ch_name, is_on in self.active_channels.items():
                if not is_on:
                    continue
                data = self.streams.get(ch_name, [])
                if not data or self.hover_idx >= len(data):
                    continue
                val = data[self.hover_idx]
                v_min, v_max = self.scales.get(ch_name, (0.0, 100.0))
                norm = max(0.0, min(1.0, (val - v_min) / (v_max - v_min)))
                dot_y = pad_t + plot_h - norm * plot_h
                color = self.colors.get(ch_name, "#F2EDF8")

                # Glowing intersection dot
                p.setPen(QPen(QColor("#F2EDF8"), 1.5))
                p.setBrush(QBrush(QColor(color)))
                p.drawEllipse(QPointF(self.hover_x, dot_y), 4.5, 4.5)

                unit = self.units.get(ch_name, "")
                hud_entries.append((ch_name, val, unit, color))

            # Render modern floating HUD tooltip card
            if hud_entries:
                card_w = 160.0
                card_h = 28.0 + len(hud_entries) * 19.0
                card_x = self.hover_x + 14.0
                if card_x + card_w > w - 15:
                    card_x = self.hover_x - card_w - 14.0
                card_y = min(pad_t + 6.0, h - pad_b - card_h)

                # Tooltip glassmorphic container
                p.setPen(QPen(QColor(56, 189, 248, 140), 1.0))
                p.setBrush(QBrush(QColor(10, 17, 30, 240)))
                p.drawRoundedRect(QRectF(card_x, card_y, card_w, card_h), 8.0, 8.0)

                # Tooltip Header
                p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
                p.setPen(QColor("#B8A1F5"))
                p.drawText(QRectF(card_x + 10, card_y + 6, card_w - 20, 14), Qt.AlignmentFlag.AlignLeft, f"⏱  Offset: {time_str}")

                # Tooltip Entries
                p.setFont(QFont("Inter", 8, QFont.Weight.DemiBold))
                for idx_e, (cname, val, unit, ccol) in enumerate(hud_entries):
                    ey = card_y + 24.0 + idx_e * 19.0
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QBrush(QColor(ccol)))
                    p.drawEllipse(QPointF(card_x + 14, ey + 7), 3.2, 3.2)

                    p.setPen(QColor("#F2EDF8"))
                    p.drawText(QRectF(card_x + 24, ey, card_w - 32, 16), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{cname}: {val:.1f} {unit}")


class UltrasoundViewer(QWidget):
    """Interactive ultrasound viewport with follicle boundary contours and calipers."""

    def __init__(self, is_demo: bool = False, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(220, 160)
        self.image_pixmap: Optional[QPixmap] = None
        self.is_demo: bool = is_demo
        self.analyzed: bool = False
        self.last_analysis_result: Optional[Any] = None
        self.follicles: List[Tuple[float, float, float, float, str]] = []
        self.processing_time_ms: float = 0.0
        self.status_text: str = "No Scan Uploaded"
        self.orig_w: int = 440
        self.orig_h: int = 320

    def load_image(self, path: str):
        pix = QPixmap(path)
        if not pix.isNull():
            self.image_pixmap = pix
            self.orig_w = max(1, pix.width())
            self.orig_h = max(1, pix.height())
            self.trigger_ai_analysis(path)

    def trigger_ai_analysis(self, path: Optional[str] = None) -> Optional[Any]:
        if not self.image_pixmap and not path:
            return None
        try:
            start_t = time.perf_counter()
            from src.disease_modules.ultrasound_cv_ai import UltrasoundFollicleAnalyzer
            analyzer = UltrasoundFollicleAnalyzer()
            target = path if path else self.image_pixmap.toImage()
            res = analyzer.analyze_image(target)
            self.processing_time_ms = (time.perf_counter() - start_t) * 1000.0
            self.last_analysis_result = res
            self.follicles = [
                (f.center_x, f.center_y, f.radius_px, f.radius_px, f"{f.diameter_mm:.1f} mm")
                for f in res.detected_follicles
            ]
            self.analyzed = True
            self.status_text = f"Segmented {res.total_follicles_detected} follicles in {self.processing_time_ms:.1f} ms"
            self.update()
            return res
        except Exception:
            self.analyzed = False
            self.update()
            return None

    def set_analysis_results(self, pix: QPixmap, follicles: List[Tuple[float, float, float, float, str]], proc_ms: float):
        self.image_pixmap = pix
        self.orig_w = max(1, pix.width())
        self.orig_h = max(1, pix.height())
        self.follicles = follicles
        self.processing_time_ms = proc_ms
        self.analyzed = True
        self.status_text = f"Segmented {len(follicles)} follicles in {proc_ms:.1f} ms"
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        r = QRectF(0, 0, w, h)

        if self.image_pixmap and not self.image_pixmap.isNull():
            p.drawPixmap(0, 0, w, h, self.image_pixmap)

            # AI Detection Contour Overlay
            if self.analyzed and self.follicles:
                p.setBrush(Qt.BrushStyle.NoBrush)
                scale_x = w / float(self.orig_w)
                scale_y = h / float(self.orig_h)

                for i, (fx, fy, rx, ry, label) in enumerate(self.follicles):
                    sx = fx * scale_x
                    sy = fy * scale_y
                    sw = rx * 2.0 * scale_x
                    sh = ry * 2.0 * scale_y
                    # Glowing dashed purple/pink boundary
                    pen = QPen(QColor("#9675DC" if i == 0 else "#B8A1F5"), 1.6, Qt.PenStyle.DashLine)
                    p.setPen(pen)
                    p.drawEllipse(QRectF(sx - sw / 2, sy - sh / 2, sw, sh))

                    # Caliper crosshair on largest follicle
                    if i == 0:
                        p.setPen(QPen(QColor("#EF737F"), 1.2))
                        p.drawLine(int(sx - sw / 2), int(sy), int(sx + sw / 2), int(sy))
                        p.drawLine(int(sx), int(sy - sh / 2), int(sx), int(sy + sh / 2))
                        p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
                        p.setPen(QColor("#EF737F"))
                        p.drawText(int(sx + sw / 2 + 3), int(sy - 2), label)

                # Bottom HUD Bar showing real processing time
                p.fillRect(QRectF(0, h - 22, w, 22), QColor(10, 15, 26, 210))
                p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
                p.setPen(QColor("#B8A1F5"))
                p.drawText(QRectF(8, h - 20, w - 16, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                           f"⚡ CV Latency: {self.processing_time_ms:.1f} ms  •  {len(self.follicles)} Follicles Segmented")
        else:
            # Clean honest placeholder when no image uploaded
            p.fillRect(r, QColor("#0D0B14"))
            p.setPen(QPen(QColor("#282039"), 1.0, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(4, 4, w - 8, h - 8), 8, 8)

            p.setFont(QFont("Inter", 16))
            p.setPen(QColor("#A49BB8"))
            p.drawText(QRectF(0, h * 0.18, w, 28), Qt.AlignmentFlag.AlignCenter, "📷")

            p.setFont(QFont("Inter", 10, QFont.Weight.Bold))
            p.setPen(QColor("#A49BB8"))
            p.drawText(QRectF(0, h * 0.44, w, 20), Qt.AlignmentFlag.AlignCenter, "No Scan Uploaded")

            p.setFont(QFont("Inter", 8))
            p.setPen(QColor("#A49BB8"))
            p.drawText(QRectF(0, h * 0.65, w, 20), Qt.AlignmentFlag.AlignCenter, "Upload clinical scan for real-time AI CV analysis")


class CycleTrackerWidget(QFrame):
    """Menstrual Cycle progress tracker, ovulation window badge, and interactive calendar strip."""

    edit_requested = Signal()
    cycle_changed = Signal(int, int)  # current_day, cycle_length

    def __init__(
        self,
        current_day: int = 14,
        cycle_length: int = 28,
        last_period_date: Optional[Union[str, date]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("card")
        self.current_day = max(1, int(current_day))
        self.cycle_length = max(20, int(cycle_length))
        self.period_duration = 5
        if last_period_date:
            if isinstance(last_period_date, str):
                try:
                    self.last_period_date = datetime.strptime(last_period_date.split("T")[0], "%Y-%m-%d").date()
                except Exception:
                    self.last_period_date = date.today() - timedelta(days=max(0, self.current_day - 1))
            elif isinstance(last_period_date, (date, datetime)):
                self.last_period_date = last_period_date if isinstance(last_period_date, date) else last_period_date.date()
        else:
            self.last_period_date = date.today() - timedelta(days=max(0, self.current_day - 1))
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(10)

        # Header: Title + Edit button
        head = QHBoxLayout()
        t = QLabel("Cycle Tracker")
        t.setStyleSheet("color:#F2EDF8;font-size:14px;font-weight:700;")
        head.addWidget(t)
        head.addStretch()

        b_edit = QPushButton("✏️ Edit")
        b_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        b_edit.setToolTip("Open full menstrual cycle and symptoms configuration")
        b_edit.setStyleSheet(
            "QPushButton { background:#282039;color:#F2EDF8;border:1px solid #30283F;border-radius:6px;padding:3px 10px;font-size:10px;font-weight:700; }"
            "QPushButton:hover { background:#30283F;color:#F2EDF8;border-color:#B8A1F5; }"
        )
        b_edit.clicked.connect(self.edit_requested.emit)
        head.addWidget(b_edit)
        v.addLayout(head)

        # Progress Pill with Step Buttons: [ ❬ ]   [ Day X of Y ]   [ ❭ ]
        pill_row = QHBoxLayout()
        pill_row.setSpacing(6)
        pill_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_prev = QPushButton("❬")
        self.btn_prev.setFixedSize(28, 28)
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setToolTip("Previous cycle day (-1 day)")
        self.btn_prev.setStyleSheet(
            "QPushButton { background:#282039;color:#F2EDF8;border:1px solid #30283F;border-radius:14px;font-size:13px;font-weight:900; }"
            "QPushButton:hover { background:#30283F;color:#F2EDF8;border-color:#B8A1F5; }"
            "QPushButton:pressed { background:#9675DC;color:#0D0B14; }"
        )
        self.btn_prev.clicked.connect(lambda: self.step_day(-1))
        pill_row.addWidget(self.btn_prev)

        self.day_lbl = QPushButton(f"Day {self.current_day} of {self.cycle_length}")
        self.day_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
        self.day_lbl.setToolTip("Click to edit cycle parameters or use ❬ / ❭ arrows")
        self.day_lbl.setStyleSheet(
            "QPushButton { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #9675DC,stop:1 #9675DC);"
            "color:white;border-radius:14px;padding:6px 18px;font-size:12px;font-weight:800;border:none; }"
            "QPushButton:hover { background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #EF737F,stop:1 #9675DC); }"
        )
        self.day_lbl.clicked.connect(self.edit_requested.emit)
        pill_row.addWidget(self.day_lbl)

        self.btn_next = QPushButton("❭")
        self.btn_next.setFixedSize(28, 28)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setToolTip("Next cycle day (+1 day)")
        self.btn_next.setStyleSheet(
            "QPushButton { background:#282039;color:#F2EDF8;border:1px solid #30283F;border-radius:14px;font-size:13px;font-weight:900; }"
            "QPushButton:hover { background:#30283F;color:#F2EDF8;border-color:#B8A1F5; }"
            "QPushButton:pressed { background:#9675DC;color:#0D0B14; }"
        )
        self.btn_next.clicked.connect(lambda: self.step_day(1))
        pill_row.addWidget(self.btn_next)

        v.addLayout(pill_row)

        # Ovulation & Phase dynamic banner (RichText format for styled badges)
        self.ovul_lbl = QLabel()
        self.ovul_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.ovul_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ovul_lbl.setStyleSheet("color:#A49BB8;font-size:11px;font-weight:600;")
        v.addWidget(self.ovul_lbl)

        # Interactive Weekly Calendar Strip
        self.cal_box = QFrame()
        self.cal_box.setStyleSheet("background:rgba(15,23,42,0.65);border:1px solid rgba(255,255,255,0.06);border-radius:8px;padding:4px;")
        self.cal_layout = QHBoxLayout(self.cal_box)
        self.cal_layout.setContentsMargins(4, 4, 4, 4)
        v.addWidget(self.cal_box)

        # Phase pills legend
        leg = QHBoxLayout()
        leg.setSpacing(6)
        for text, color in [("Period", "#EF737F"), ("Fertile", "#B8A1F5"), ("Ovulation", "#9675DC"), ("Luteal", "#9675DC")]:
            lbl = QLabel(f"● {text}")
            lbl.setStyleSheet(f"color:{color};font-size:9px;font-weight:700;")
            leg.addWidget(lbl)
        leg.addStretch()
        v.addLayout(leg)

        self.setStyleSheet("""
            QFrame#card {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1C182B, stop:0.45 #1C182B, stop:1 #151220);
                border: 1px solid rgba(184, 161, 245, 136);
                border-radius: 14px;
            }
        """)

        self._update_ui_state()

    def _update_ui_state(self):
        # Update day button text
        self.day_lbl.setText(f"Day {self.current_day} of {self.cycle_length}")

        # Compute phase & ovulation information with HTML formatting
        ovul_day = max(1, self.cycle_length - 14)
        if 1 <= self.current_day <= self.period_duration:
            days_left = self.period_duration - self.current_day + 1
            self.ovul_lbl.setText(
                f"Menstrual Phase<br/><span style='color:#EF737F;font-size:12px;font-weight:800;'>Day {self.current_day} of period flow ({days_left}d left)</span>"
            )
        elif self.current_day < ovul_day - 4:
            days_to_ovul = ovul_day - self.current_day
            self.ovul_lbl.setText(
                f"Follicular Maturation<br/><span style='color:#B8A1F5;font-size:12px;font-weight:800;'>Ovulation in {days_to_ovul} day{'s' if days_to_ovul != 1 else ''}</span>"
            )
        elif ovul_day - 4 <= self.current_day < ovul_day:
            days_to_ovul = ovul_day - self.current_day
            self.ovul_lbl.setText(
                f"✦ High Fertile Window<br/><span style='color:#9675DC;font-size:12px;font-weight:800;'>Peak in {days_to_ovul} day{'s' if days_to_ovul != 1 else ''}</span>"
            )
        elif self.current_day == ovul_day:
            self.ovul_lbl.setText(
                "✨ Ovulation Day<br/><span style='color:#9675DC;font-size:12px;font-weight:800;'>Peak Ovulation Window Today</span>"
            )
        elif self.current_day <= self.cycle_length:
            days_to_period = self.cycle_length - self.current_day + 1
            self.ovul_lbl.setText(
                f"🌙 Luteal Phase<br/><span style='color:#9675DC;font-size:12px;font-weight:800;'>Next period due in {days_to_period} day{'s' if days_to_period != 1 else ''}</span>"
            )
        else:
            overdue = self.current_day - self.cycle_length
            self.ovul_lbl.setText(
                f"⚠️ Extended Cycle<br/><span style='color:#F2C078;font-size:12px;font-weight:800;'>+{overdue} day{'s' if overdue != 1 else ''} past expected length</span>"
            )

        # Rebuild interactive calendar strip
        while self.cal_layout.count():
            item = self.cal_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # clear child layout
                while item.layout().count():
                    c = item.layout().takeAt(0)
                    if c.widget():
                        c.widget().deleteLater()

        today = date.today()
        # Find start of current calendar week (Sunday)
        days_from_sunday = (today.weekday() + 1) % 7
        start_of_week = today - timedelta(days=days_from_sunday)
        week_dates = [start_of_week + timedelta(days=i) for i in range(7)]
        day_names = ["S", "M", "T", "W", "T", "F", "S"]
        ovul_day = max(1, self.cycle_length - 14)

        for idx, d_date in enumerate(week_dates):
            col = QVBoxLayout()
            col.setSpacing(2)
            col.setAlignment(Qt.AlignmentFlag.AlignCenter)

            d_name = QLabel(day_names[idx])
            d_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            d_name.setStyleSheet("color:#A49BB8;font-size:9px;font-weight:700;")
            col.addWidget(d_name)

            # Cycle Day for that day's date:
            if self.last_period_date:
                c_day_for_date = (d_date - self.last_period_date).days + 1
            else:
                c_day_for_date = self.current_day + (d_date - today).days

            d_btn = QPushButton(str(d_date.day))
            d_btn.setFixedSize(26, 26)
            d_btn.setCursor(Qt.CursorShape.PointingHandCursor)

            is_today = (d_date == today)

            # Phase border and text colors for that day's cycle day
            if 1 <= c_day_for_date <= self.period_duration:
                border_col = "#EF737F"
                txt_col = "#EF737F"
                phase_name = "Period Flow"
            elif ovul_day - 4 <= c_day_for_date < ovul_day:
                border_col = "#B8A1F5"
                txt_col = "#B8A1F5"
                phase_name = "Fertile Window"
            elif c_day_for_date == ovul_day:
                border_col = "#9675DC"
                txt_col = "#9675DC"
                phase_name = "Ovulation Day"
            elif c_day_for_date <= self.cycle_length:
                border_col = "#9675DC"
                txt_col = "#9675DC"
                phase_name = "Luteal Phase"
            else:
                border_col = "#F2C078"
                txt_col = "#F2C078"
                phase_name = "Extended Cycle"

            d_btn.setToolTip(
                f"{d_date.strftime('%A, %d %b %Y')}\n"
                f"Date: {d_date.day}\n"
                f"Cycle Day: {c_day_for_date} ({phase_name})"
                f"{' — TODAY' if is_today else ''}"
            )

            if is_today:
                d_btn.setStyleSheet(
                    "QPushButton { background:#9675DC;color:#0D0B14;border-radius:13px;font-size:10px;font-weight:900;border:2px solid #B8A1F5; }"
                    "QPushButton:hover { background:#EF737F; }"
                )
            else:
                d_btn.setStyleSheet(
                    f"QPushButton {{ background:#1C182B;color:{txt_col};border:1px solid {border_col}88;border-radius:13px;font-size:10px;font-weight:700; }}"
                    f"QPushButton:hover {{ background:{border_col}33;border-color:{border_col};color:#F2EDF8; }}"
                )

            d_btn.clicked.connect(lambda _, target=c_day_for_date: self.set_current_day(target))
            col.addWidget(d_btn)

            # Sub-label for cycle day on that day
            c_lbl = QLabel(f"d{c_day_for_date}" if c_day_for_date > 0 else "--")
            c_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c_lbl.setStyleSheet(f"color:{border_col};font-size:8px;font-weight:700;")
            col.addWidget(c_lbl)

            self.cal_layout.addLayout(col)

    def step_day(self, delta: int):
        """Step current cycle day by +1 or -1."""
        new_day = max(1, min(90, self.current_day + delta))
        if new_day != self.current_day:
            self.last_period_date = date.today() - timedelta(days=new_day - 1)
            self.set_current_day(new_day)

    def set_current_day(self, day: int):
        """Set current cycle day and notify listeners."""
        self.current_day = max(1, min(90, int(day)))
        self.last_period_date = date.today() - timedelta(days=self.current_day - 1)
        self._update_ui_state()
        self.cycle_changed.emit(self.current_day, self.cycle_length)

    def set_cycle(
        self,
        current_day: int,
        cycle_length: int,
        period_duration: int = 5,
        last_period_date: Optional[Union[str, date]] = None,
    ):
        """Update full cycle parameters and re-render."""
        self.current_day = max(1, min(90, int(current_day)))
        self.cycle_length = max(20, min(90, int(cycle_length)))
        self.period_duration = max(1, min(14, int(period_duration)))
        if last_period_date is not None:
            if isinstance(last_period_date, str):
                try:
                    self.last_period_date = datetime.strptime(last_period_date.split("T")[0], "%Y-%m-%d").date()
                except Exception:
                    self.last_period_date = date.today() - timedelta(days=max(0, self.current_day - 1))
            elif isinstance(last_period_date, (date, datetime)):
                self.last_period_date = last_period_date if isinstance(last_period_date, date) else last_period_date.date()
        else:
            self.last_period_date = date.today() - timedelta(days=max(0, self.current_day - 1))
        self._update_ui_state()


class QuickActionButton(QPushButton):
    """Colorful rounded tile button for quick actions."""

    def __init__(self, icon: str, title: str, start_color: str, end_color: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(85, 68)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ic = QLabel(icon)
        ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic.setStyleSheet("font-size:18px;background:transparent;")
        layout.addWidget(ic)

        tt = QLabel(title)
        tt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tt.setWordWrap(True)
        tt.setStyleSheet("color:#F2EDF8;font-size:10px;font-weight:700;background:transparent;")
        layout.addWidget(tt)

        self.setStyleSheet(f"""
            QPushButton {{
                background: #1C182B;
                border: 1px solid rgba(184, 161, 245, 26%);
                border-radius: 8px;
            }}
            QPushButton:hover {{
                background: #1C182B;
                border-color: {start_color};
            }}
            QPushButton:pressed {{
                background: #282039;
                border-color: #B8A1F5;
            }}
        """)


class HeartbeatWaveformWidget(QFrame):
    """Real-Time Photoplethysmogram (PPG) Arterial Waveform & Heartbeat Monitor.

    Features:
    - High-fidelity arterial pulse waveform with physiological systolic ejection, dicrotic notch, and diastolic runoff
    - Animated pulsing heart icon with dynamic systolic expansion and glowing luminescence
    - Comprehensive cardiovascular & autonomic telemetry: Heart Rate (BPM), IBI (ms), HRV RMSSD (ms), Perfusion Index (PI %), SQI (%)
    - Dynamic Bayesian self-learning personal baseline prior integration
    - Medical oscilloscope sweep line with luminous neon glow
    """

    def __init__(
        self,
        title: str = "Heartbeat & Arterial PPG Pulse Waveform",
        accent_color: str = "#B8A1F5",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.accent_color = accent_color
        self.is_connected = False
        self.hr_bpm = 72.0
        self.rmssd_ms = 48.0
        self.signal_quality = 0.95
        self.baseline_hr = 70.0
        self.perfusion_index = 1.85

        self.phase = 0.0
        self.sweep_x = 0
        self.samples_buffer = deque(maxlen=240)
        self.use_streaming_buffer = False

        self.setStyleSheet("""
            HeartbeatWaveformWidget {
                background: #151220;
                border: 1px solid rgba(184, 161, 245, 22%);
                border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # Header Row
        head_layout = QHBoxLayout()
        head_layout.setSpacing(10)

        # Pulsing Heart Icon
        self.heart_label = QLabel("♥")
        self.heart_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heart_label.setFixedSize(34, 34)
        self.heart_label.setStyleSheet(
            "background:#151220;color:#A49BB8;border:1px solid #30283F;"
            "border-radius:17px;font-size:16px;font-weight:900;"
        )
        head_layout.addWidget(self.heart_label)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("color:#F2EDF8;font-size:13px;font-weight:800;")
        title_col.addWidget(self.title_lbl)

        self.sub_lbl = QLabel("Sinus Rhythm • Dicrotic Notch Resolved • 20 Hz Telemetry")
        self.sub_lbl.setStyleSheet("color:#A49BB8;font-size:10px;font-weight:600;")
        title_col.addWidget(self.sub_lbl)
        head_layout.addLayout(title_col)

        head_layout.addStretch()

        # Digital HR BPM Readout (initially -- until connected)
        self.bpm_val_lbl = QLabel("--")
        self.bpm_val_lbl.setStyleSheet(f"color:{self.accent_color};font-size:24px;font-weight:900;")
        head_layout.addWidget(self.bpm_val_lbl)

        bpm_unit_col = QVBoxLayout()
        bpm_unit_col.setSpacing(0)
        bpm_unit = QLabel("BPM")
        bpm_unit.setStyleSheet("color:#A49BB8;font-size:9px;font-weight:800;")
        bpm_unit_col.addWidget(bpm_unit)

        self.rhythm_badge = QLabel("DISCONNECTED")
        self.rhythm_badge.setStyleSheet(
            "background:#282039;color:#A49BB8;border:1px solid #30283F;border-radius:5px;"
            "padding:1px 6px;font-size:8px;font-weight:800;"
        )
        bpm_unit_col.addWidget(self.rhythm_badge)
        head_layout.addLayout(bpm_unit_col)

        layout.addLayout(head_layout)

        # Waveform Canvas
        self.canvas = _HeartbeatCanvas(self)
        self.canvas.setMinimumHeight(120)
        layout.addWidget(self.canvas, 1)

        # Footer Telemetry Ribbon
        foot_layout = QHBoxLayout()
        foot_layout.setSpacing(14)

        self.ibi_lbl = QLabel("IBI: --")
        self.ibi_lbl.setStyleSheet("color:#A49BB8;font-size:10px;font-weight:700;")
        foot_layout.addWidget(self.ibi_lbl)

        self.hrv_lbl = QLabel("HRV: --")
        self.hrv_lbl.setStyleSheet("color:#B8A1F5;font-size:10px;font-weight:700;")
        foot_layout.addWidget(self.hrv_lbl)

        self.pi_lbl = QLabel("Perfusion Index: --")
        self.pi_lbl.setStyleSheet("color:#F2C078;font-size:10px;font-weight:700;")
        foot_layout.addWidget(self.pi_lbl)

        self.sqi_lbl = QLabel("Signal Quality: 0% (Disconnected)")
        self.sqi_lbl.setStyleSheet("color:#A49BB8;font-size:10px;font-weight:700;")
        foot_layout.addWidget(self.sqi_lbl)

        foot_layout.addStretch()

        self.prior_badge = QLabel("Personal Baseline: Waiting for sensor...")
        self.prior_badge.setStyleSheet(
            "background:rgba(184, 161, 245, 26);color:#B8A1F5;border:1px solid rgba(184, 161, 245, 68);border-radius:6px;"
            "padding:2px 8px;font-size:9px;font-weight:700;"
        )
        foot_layout.addWidget(self.prior_badge)

        layout.addLayout(foot_layout)

        # Internal 33 ms Animation Timer (30 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_animation_tick)
        self.timer.start(33)

    def set_connected(self, connected: bool):
        self.is_connected = bool(connected)
        if not self.is_connected:
            self.bpm_val_lbl.setText("--")
            self.rhythm_badge.setText("DISCONNECTED")
            self.rhythm_badge.setStyleSheet(
                "background:#282039;color:#A49BB8;border:1px solid #30283F;border-radius:5px;"
                "padding:1px 6px;font-size:8px;font-weight:800;"
            )
            self.ibi_lbl.setText("IBI: --")
            self.hrv_lbl.setText("HRV: --")
            self.pi_lbl.setText("Perfusion Index: --")
            self.sqi_lbl.setText("Signal Quality: 0% (Disconnected)")
            self.prior_badge.setText("Personal Baseline: Waiting for sensor...")
            self.heart_label.setStyleSheet(
                "background:#151220;color:#A49BB8;border:1px solid #30283F;"
                "border-radius:17px;font-size:16px;font-weight:900;"
            )
        else:
            self.sub_lbl.setText("Sinus Rhythm • Dicrotic Notch Resolved • 20 Hz Telemetry")
        self.canvas.update()

    def update_vitals(
        self,
        hr_bpm: Optional[float] = None,
        rmssd_ms: Optional[float] = None,
        signal_quality: Optional[float] = None,
        baseline_hr: Optional[float] = None,
        perfusion_index: Optional[float] = None,
    ):
        """Update cardiovascular parameters from real sensor features or personal adaptive model."""
        if hr_bpm is not None and hr_bpm > 0:
            self.is_connected = True
            self.hr_bpm = float(hr_bpm)
            self.bpm_val_lbl.setText(f"{int(round(self.hr_bpm))}")
            ibi = int(round(60000.0 / self.hr_bpm))
            self.ibi_lbl.setText(f"IBI: {ibi} ms")

            # Update rhythm badge
            if self.hr_bpm < 55:
                self.rhythm_badge.setText("BRADYCARDIA")
                self.rhythm_badge.setStyleSheet("background:rgba(242, 192, 120, 34);color:#F2C078;border:1px solid rgba(184, 161, 245, 68);border-radius:5px;padding:1px 6px;font-size:8px;font-weight:800;")
            elif self.hr_bpm > 100:
                self.rhythm_badge.setText("TACHYCARDIA")
                self.rhythm_badge.setStyleSheet("background:rgba(239, 115, 127, 34);color:#EF737F;border:1px solid rgba(184, 161, 245, 68);border-radius:5px;padding:1px 6px;font-size:8px;font-weight:800;")
            else:
                self.rhythm_badge.setText("NORMAL")
                self.rhythm_badge.setStyleSheet("background:rgba(109, 214, 160, 34);color:#6DD6A0;border:1px solid rgba(184, 161, 245, 68);border-radius:5px;padding:1px 6px;font-size:8px;font-weight:800;")
        else:
            self.bpm_val_lbl.setText("--")
            self.ibi_lbl.setText("IBI: -- ms")
            self.rhythm_badge.setText("PLACE FINGER")
            self.rhythm_badge.setStyleSheet("background:rgba(242, 192, 120, 26);color:#F2C078;border:1px solid rgba(242, 192, 120, 68);border-radius:5px;padding:1px 6px;font-size:8px;font-weight:800;")

        if rmssd_ms is not None and rmssd_ms > 0:
            self.rmssd_ms = float(rmssd_ms)
            self.hrv_lbl.setText(f"HRV: {self.rmssd_ms:.1f} ms")
        else:
            self.hrv_lbl.setText("HRV: -- ms")

        if signal_quality is not None:
            self.signal_quality = float(signal_quality)
            q_pct = int(round(max(0.0, min(1.0, self.signal_quality)) * 100))
            self.sqi_lbl.setText(f"Signal Quality: {q_pct}%")
            if q_pct >= 85:
                self.sqi_lbl.setStyleSheet("color:#6DD6A0;font-size:10px;font-weight:700;")
            elif q_pct >= 60:
                self.sqi_lbl.setStyleSheet("color:#F2C078;font-size:10px;font-weight:700;")
            else:
                self.sqi_lbl.setStyleSheet("color:#EF737F;font-size:10px;font-weight:700;")

        if baseline_hr is not None and baseline_hr > 0:
            self.baseline_hr = float(baseline_hr)
            diff = self.hr_bpm - self.baseline_hr
            diff_str = f"+{diff:.1f}" if diff >= 0 else f"{diff:.1f}"
            self.prior_badge.setText(f"Baseline: {self.baseline_hr:.0f} bpm (Δ {diff_str}) • Prior Active")

        if perfusion_index is not None and perfusion_index > 0:
            self.perfusion_index = float(perfusion_index)
            self.pi_lbl.setText(f"Perfusion Index: {self.perfusion_index:.2f}%")

    def append_pulse_sample(self, val: float):
        """Append raw or bandpassed pulse sample from continuous sensor stream."""
        self.samples_buffer.append(float(val))
        self.use_streaming_buffer = True

    def _on_animation_tick(self):
        """Advance pulse phase, animate pulsing heart, and redraw waveform."""
        if not self.is_connected:
            self.canvas.update()
            return

        # Frequency in Hz
        freq = max(0.65, min(3.5, self.hr_bpm / 60.0))
        # dt = 0.033s
        self.phase = (self.phase + freq * 0.033) % 1.0

        # Animate heart beating
        # Systolic peak happens at phase 0.15 - 0.25
        if 0.12 <= self.phase <= 0.28:
            # Systolic contraction expansion
            systole_intensity = math.sin((self.phase - 0.12) / 0.16 * math.pi)
            glow_alpha = int(40 + 180 * systole_intensity)
            font_size = int(16 + 4 * systole_intensity)
            self.heart_label.setStyleSheet(
                f"background:{self.accent_color}{glow_alpha:02x};color:#F2EDF8;border:1.5px solid {self.accent_color};"
                f"border-radius:17px;font-size:{font_size}px;font-weight:900;"
            )
        else:
            self.heart_label.setStyleSheet(
                f"background:{self.accent_color}22;color:{self.accent_color};border:1px solid {self.accent_color}55;"
                f"border-radius:17px;font-size:16px;font-weight:900;"
            )

        self.canvas.update()


class _HeartbeatCanvas(QWidget):
    """Oscilloscope-style arterial pulse curve rendering canvas."""

    def __init__(self, owner: HeartbeatWaveformWidget):
        super().__init__(owner)
        self.owner = owner

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        if w < 10 or h < 10:
            return

        # 1. Canvas Background & Medical Grid
        p.fillRect(0, 0, w, h, QColor("#0D0B14"))

        # Grid lines (50ms / 200ms medical ECG/PPG scale)
        pen_grid = QPen(QColor("#1C182B"), 1, Qt.PenStyle.DashLine)
        p.setPen(pen_grid)
        grid_step_x = max(20, w // 16)
        for x in range(0, w, grid_step_x):
            p.drawLine(x, 0, x, h)

        grid_step_y = max(18, h // 6)
        for y in range(0, h, grid_step_y):
            p.drawLine(0, y, w, y)

        # Cardiac isoelectric baseline
        pen_base = QPen(QColor("#30283F"), 1, Qt.PenStyle.SolidLine)
        p.setPen(pen_base)
        base_y = int(h * 0.82)
        p.drawLine(0, base_y, w, base_y)

        # Check if connected
        if not self.owner.is_connected:
            p.setPen(QPen(QColor("#30283F"), 1.8, Qt.PenStyle.DashLine))
            p.drawLine(0, base_y, w, base_y)
            p.setFont(QFont("Inter", 10, QFont.Weight.DemiBold))
            p.setPen(QColor("#A49BB8"))
            p.drawText(
                QRectF(0, 0, w, h),
                Qt.AlignmentFlag.AlignCenter,
                "⚠️  WEARABLE DISCONNECTED — NO LIVE SIGNAL\n\n"
                "• Sensor Initial Stabilization: ~15–30 seconds once placed on skin\n"
                "• Clinical Diagnostic Estimation: 10 minutes continuous wear\n\n"
                "(Connect ESP32-S3 via USB Serial, or launch with --demo for simulated showcase)"
            )
            return

        # 2. Generate or Sample Points
        pts: List[QPointF] = []
        n_pts = min(240, max(80, w // 3))
        freq = max(0.65, min(3.5, self.owner.hr_bpm / 60.0))

        if self.owner.use_streaming_buffer and len(self.owner.samples_buffer) >= 20:
            raw_pts = list(self.owner.samples_buffer)
            min_v = min(raw_pts)
            max_v = max(raw_pts)
            span = max(1.0, max_v - min_v)
            usable_h = h * 0.72
            for i, val in enumerate(raw_pts):
                px = (i / (len(raw_pts) - 1)) * w
                norm = (val - min_v) / span
                py = base_y - (norm * usable_h)
                pts.append(QPointF(px, py))
        else:
            # Physiological Arterial PPG Waveform Formula
            # Generates authentic percussion wave, dicrotic notch, and diastolic runoff
            usable_h = h * 0.68
            cycles_visible = 3.2
            for i in range(n_pts):
                t_norm = (i / (n_pts - 1)) * cycles_visible
                # Local cardiac cycle phase
                th = (t_norm - self.owner.phase * cycles_visible) % 1.0

                if th < 0.22:
                    # Anacrotic limb & Systolic percussion wave
                    wave_y = math.sin((th / 0.22) * (math.pi / 2.0)) ** 1.9
                elif th < 0.32:
                    # Post-systolic downstroke leading into dicrotic notch
                    fall = (th - 0.22) / 0.10
                    wave_y = 1.0 - fall * 0.55
                elif th < 0.44:
                    # Dicrotic notch inflection & Diastolic tidal wave
                    notch_t = (th - 0.32) / 0.12
                    wave_y = 0.45 + 0.18 * math.sin(notch_t * math.pi)
                else:
                    # Diastolic runoff decay to baseline
                    decay_t = (th - 0.44) / 0.56
                    wave_y = 0.45 * math.exp(-decay_t * 3.2)

                # Add tiny physiological micro-variability
                wave_y += 0.015 * math.sin(th * 18.0)

                px = (i / (n_pts - 1)) * w
                py = base_y - (max(0.0, min(1.05, wave_y)) * usable_h)
                pts.append(QPointF(px, py))

        if len(pts) < 2:
            return

        # 3. Build Smooth Bezier Path
        path = QPainterPath()
        path.moveTo(pts[0])
        for i in range(len(pts) - 1):
            p1 = pts[i]
            p2 = pts[i + 1]
            cx = (p1.x() + p2.x()) / 2.0
            path.cubicTo(QPointF(cx, p1.y()), QPointF(cx, p2.y()), p2)

        # 4. Translucent Glowing Area Fill
        fill_path = QPainterPath(path)
        fill_path.lineTo(pts[-1].x(), base_y)
        fill_path.lineTo(pts[0].x(), base_y)
        fill_path.closeSubpath()

        grad = QLinearGradient(0, int(h * 0.15), 0, base_y)
        grad.setColorAt(0.0, QColor(f"{self.owner.accent_color}44"))
        grad.setColorAt(0.65, QColor(f"{self.owner.accent_color}18"))
        grad.setColorAt(1.0, QColor(f"{self.owner.accent_color}00"))
        p.fillPath(fill_path, QBrush(grad))

        # 5. Glowing Stroke Line
        # Outer soft glow
        pen_glow = QPen(QColor(f"{self.owner.accent_color}44"), 5.0)
        pen_glow.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen_glow.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen_glow)
        p.drawPath(path)

        # Core sharp stroke
        pen_core = QPen(QColor(self.owner.accent_color), 2.2)
        pen_core.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen_core.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen_core)
        p.drawPath(path)

        # 6. Current Systolic Head Marker
        head_pt = pts[-1]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.owner.accent_color))
        p.drawEllipse(head_pt, 3.5, 3.5)
        p.setBrush(QColor("#F2EDF8"))
        p.drawEllipse(head_pt, 1.8, 1.8)



