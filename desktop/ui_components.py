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
from typing import List, Optional, Tuple, Dict, Any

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
        percent: float = 73.0,
        title: str = "73%",
        subtitle: str = "Moderate Risk",
        start_color: str = "#ec4899",
        end_color: str = "#3b82f6",
        track_color: str = "#162033",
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

    def set_percent(self, val: float, title: Optional[str] = None, subtitle: Optional[str] = None):
        self.percent = max(0.0, min(100.0, float(val)))
        if title is not None:
            self.title = title
        if subtitle is not None:
            self.subtitle = subtitle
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
        p.setPen(QColor("#f8fafc"))
        font_main = QFont("Inter", int(side * 0.22), QFont.Weight.Bold)
        p.setFont(font_main)
        main_text = self.title if self.title else f"{int(self.percent)}%"
        p.drawText(QRectF(cx - side / 2.0, cy - side * 0.28, side, side * 0.38),
                   Qt.AlignmentFlag.AlignCenter, main_text)

        if self.subtitle:
            p.setPen(QColor("#94a3b8"))
            font_sub = QFont("Inter", max(8, int(side * 0.09)), QFont.Weight.DemiBold)
            p.setFont(font_sub)
            p.drawText(QRectF(cx - side / 2.0, cy + side * 0.08, side, side * 0.3),
                       Qt.AlignmentFlag.AlignCenter, self.subtitle)


class WaveSparkline(QWidget):
    """High-res sparkline supporting smooth bezier curve waves or bar charts."""

    def __init__(
        self,
        values: Optional[List[float]] = None,
        color: str = "#ec4899",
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


class MetricCardWidget(QFrame):
    """Vital Metric Card matching the top row of the reference design."""

    def __init__(
        self,
        icon: str,
        title: str,
        value: str,
        unit: str,
        status_text: str,
        status_kind: str = "normal",  # "normal", "good", "calm", "light"
        accent_color: str = "#ec4899",
        sparkline_mode: str = "wave",
        initial_history: Optional[List[float]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("vitalCard")
        self.accent_color = accent_color
        self.unit = unit

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        # Top row: Icon circle + Title
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        # Icon Circle
        self.icon_circle = QLabel(icon)
        self.icon_circle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_circle.setFixedSize(34, 34)
        self.icon_circle.setStyleSheet(
            f"background:{accent_color}22;color:{accent_color};border-radius:17px;font-size:15px;"
        )
        top_row.addWidget(self.icon_circle)

        self.title_lbl = QLabel(title)
        self.title_lbl.setStyleSheet("color:#94a3b8;font-size:12px;font-weight:600;")
        top_row.addWidget(self.title_lbl)
        top_row.addStretch()
        layout.addLayout(top_row)

        # Value + Sparkline row
        mid_row = QHBoxLayout()
        mid_row.setSpacing(8)

        vbox = QVBoxLayout()
        vbox.setSpacing(4)
        self.val_lbl = QLabel(value)
        self.val_lbl.setStyleSheet("color:#f8fafc;font-size:22px;font-weight:800;")
        vbox.addWidget(self.val_lbl)

        # Status badge
        palette = {
            "normal": ("#10b98122", "#34d399"),
            "good": ("#38bdf822", "#38bdf8"),
            "calm": ("#a855f722", "#c084fc"),
            "light": ("#10b98122", "#34d399"),
            "elevated": ("#f59e0b22", "#fbbf24"),
            "warning": ("#ef444422", "#f87171"),
        }
        bg, fg = palette.get(status_kind.lower(), ("#10b98122", "#34d399"))
        self.badge_lbl = QLabel(status_text)
        self.badge_lbl.setStyleSheet(
            f"background:{bg};color:{fg};border-radius:6px;padding:2px 8px;font-size:10px;font-weight:700;"
        )
        self.badge_lbl.setFixedHeight(20)
        vbox.addWidget(self.badge_lbl)
        mid_row.addLayout(vbox)
        mid_row.addStretch()

        # Sparkline
        sample_hist = initial_history or [random.uniform(50, 80) for _ in range(16)]
        self.spark = WaveSparkline(sample_hist, color=accent_color, mode=sparkline_mode)
        self.spark.setFixedSize(85, 42)
        mid_row.addWidget(self.spark)

        layout.addLayout(mid_row)
        self.setStyleSheet("""
            QFrame#vitalCard {
                background: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 14px;
            }
            QFrame#vitalCard:hover {
                border-color: #334155;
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
    """Interactive multi-trace animated live sensor canvas with grid and time axis."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.active_channels = {
            "Heart Rate": True,
            "HRV": True,
            "Skin Temp": True,
            "GSR": False,
            "Activity": False,
            "SpO2": False,
        }
        self.colors = {
            "Heart Rate": "#ff4d79",
            "HRV": "#38bdf8",
            "Skin Temp": "#fbbf24",
            "GSR": "#c084fc",
            "Activity": "#34d399",
            "SpO2": "#60a5fa",
        }
        # Prepopulate sample historical streams
        self.streams: Dict[str, List[float]] = {
            "Heart Rate": [70 + 8 * math.sin(i * 0.18) + random.uniform(-2, 2) for i in range(60)],
            "HRV": [48 + 10 * math.cos(i * 0.14) + random.uniform(-3, 3) for i in range(60)],
            "Skin Temp": [34.2 + 0.3 * math.sin(i * 0.08) for i in range(60)],
            "GSR": [0.28 + 0.05 * math.sin(i * 0.2) for i in range(60)],
            "Activity": [30 + 15 * math.sin(i * 0.1) for i in range(60)],
            "SpO2": [98.0 + random.uniform(-0.5, 0.5) for i in range(60)],
        }

    def toggle_channel(self, channel: str, active: bool):
        self.active_channels[channel] = active
        self.update()

    def append_sample(self, row: Dict[str, Any]):
        if "hr_bpm" in row and row["hr_bpm"]:
            self.streams["Heart Rate"] = self.streams["Heart Rate"][-59:] + [float(row["hr_bpm"])]
        if "rmssd_ms" in row and row["rmssd_ms"]:
            self.streams["HRV"] = self.streams["HRV"][-59:] + [float(row["rmssd_ms"])]
        if "skin_temp_c" in row and row["skin_temp_c"]:
            self.streams["Skin Temp"] = self.streams["Skin Temp"][-59:] + [float(row["skin_temp_c"])]
        if "gsr_tonic" in row and row["gsr_tonic"]:
            self.streams["GSR"] = self.streams["GSR"][-59:] + [float(row["gsr_tonic"])]
        if "activity_level" in row and row["activity_level"]:
            self.streams["Activity"] = self.streams["Activity"][-59:] + [float(row["activity_level"])]
        if "spo2_pct" in row and row["spo2_pct"]:
            self.streams["SpO2"] = self.streams["SpO2"][-59:] + [float(row["spo2_pct"])]
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 45, 20, 15, 30
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        # Grid lines and Y ticks
        p.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DashLine))
        y_ticks = [40, 80, 120, 160]
        for val in y_ticks:
            norm = (val - 40) / 120.0
            y = pad_t + plot_h - norm * plot_h
            p.drawLine(pad_l, int(y), pad_l + plot_w, int(y))
            # Draw tick label
            p.setPen(QColor("#64748b"))
            p.setFont(QFont("Inter", 8, QFont.Weight.Medium))
            p.drawText(QRectF(5, y - 8, pad_l - 12, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(val))
            p.setPen(QPen(QColor("#1e293b"), 1, Qt.PenStyle.DashLine))

        # X Axis time labels
        time_labels = ["12:00", "12:10", "12:20", "12:30", "12:40", "12:50"]
        for i, lbl in enumerate(time_labels):
            x = pad_l + (i / (len(time_labels) - 1)) * plot_w
            p.drawText(QRectF(x - 25, h - pad_b + 8, 50, 18), Qt.AlignmentFlag.AlignCenter, lbl)

        # Plot active traces
        for ch_name, is_on in self.active_channels.items():
            if not is_on:
                continue
            data = self.streams.get(ch_name, [])
            if len(data) < 2:
                continue

            color = self.colors[ch_name]
            path = QPainterPath()
            n = len(data)

            # Normalization scale based on channel
            if ch_name == "Heart Rate":
                v_min, v_max = 40.0, 160.0
            elif ch_name == "HRV":
                v_min, v_max = 10.0, 120.0
            elif ch_name == "Skin Temp":
                v_min, v_max = 30.0, 38.0
            elif ch_name == "GSR":
                v_min, v_max = 0.1, 1.0
            elif ch_name == "Activity":
                v_min, v_max = 0.0, 100.0
            else:
                v_min, v_max = 90.0, 100.0

            pts: List[QPointF] = []
            for i, val in enumerate(data):
                px = pad_l + (i / (n - 1)) * plot_w
                norm = max(0.0, min(1.0, (val - v_min) / (v_max - v_min)))
                py = pad_t + plot_h - norm * plot_h
                pts.append(QPointF(px, py))

            path.moveTo(pts[0])
            for i in range(len(pts) - 1):
                p1 = pts[i]
                p2 = pts[i + 1]
                mid_x = (p1.x() + p2.x()) / 2.0
                path.cubicTo(QPointF(mid_x, p1.y()), QPointF(mid_x, p2.y()), p2)

            pen = QPen(QColor(color), 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(path)


class UltrasoundViewer(QWidget):
    """Interactive ultrasound viewport with follicle boundary contours and calipers."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumSize(220, 160)
        self.image_pixmap: Optional[QPixmap] = None
        self.analyzed: bool = True
        self.follicles = [
            (95, 78, 22, 18, "8.2 mm"),
            (145, 82, 18, 16, "6.5 mm"),
            (70, 110, 14, 14, "5.1 mm"),
            (120, 120, 16, 13, "5.8 mm"),
            (170, 105, 15, 15, "5.4 mm"),
            (130, 48, 12, 11, "4.2 mm"),
        ]

    def load_image(self, path: str):
        pix = QPixmap(path)
        if not pix.isNull():
            self.image_pixmap = pix
            self.update()

    def trigger_ai_analysis(self):
        self.analyzed = True
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        r = QRectF(0, 0, w, h)

        if self.image_pixmap and not self.image_pixmap.isNull():
            p.drawPixmap(0, 0, w, h, self.image_pixmap)
        else:
            # Draw synthetic high-contrast sonogram
            p.fillRect(r, QColor("#050811"))

            # Ovary parenchymal boundary
            grad = QRadialGradient(w / 2.0, h / 2.0, w * 0.45)
            grad.setColorAt(0.0, QColor("#1e293b"))
            grad.setColorAt(0.7, QColor("#0f172a"))
            grad.setColorAt(1.0, QColor("#050811"))
            p.setBrush(QBrush(grad))
            p.setPen(QPen(QColor("#334155"), 1.5, Qt.PenStyle.DashDotLine))
            p.drawEllipse(QRectF(w * 0.15, h * 0.12, w * 0.7, h * 0.76))

            # Follicular anechoic cyst pockets
            for fx, fy, rx, ry, _ in self.follicles:
                sx = (fx / 220.0) * w
                sy = (fy / 160.0) * h
                sw = (rx * 2 / 220.0) * w
                sh = (ry * 2 / 160.0) * h
                f_grad = QRadialGradient(sx, sy, sw * 0.5)
                f_grad.setColorAt(0.0, QColor("#020617"))
                f_grad.setColorAt(0.8, QColor("#0b1329"))
                f_grad.setColorAt(1.0, QColor("#1e293b"))
                p.setBrush(QBrush(f_grad))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QRectF(sx - sw / 2, sy - sh / 2, sw, sh))

        # AI Detection Contour Overlay
        if self.analyzed:
            p.setBrush(Qt.BrushStyle.NoBrush)
            for i, (fx, fy, rx, ry, label) in enumerate(self.follicles):
                sx = (fx / 220.0) * w
                sy = (fy / 160.0) * h
                sw = (rx * 2 / 220.0) * w
                sh = (ry * 2 / 160.0) * h
                # Glowing dashed purple/pink boundary
                pen = QPen(QColor("#ec4899" if i == 0 else "#818cf8"), 1.6, Qt.PenStyle.DashLine)
                p.setPen(pen)
                p.drawEllipse(QRectF(sx - sw / 2, sy - sh / 2, sw, sh))

                # Caliper crosshair on largest follicle
                if i == 0:
                    p.setPen(QPen(QColor("#f43f5e"), 1.2))
                    p.drawLine(int(sx - sw / 2), int(sy), int(sx + sw / 2), int(sy))
                    p.drawLine(int(sx), int(sy - sh / 2), int(sx), int(sy + sh / 2))
                    p.setFont(QFont("Inter", 8, QFont.Weight.Bold))
                    p.setPen(QColor("#fb7185"))
                    p.drawText(int(sx + sw / 2 + 3), int(sy - 2), label)


class CycleTrackerWidget(QFrame):
    """Menstrual Cycle progress tracker, ovulation window badge, and calendar strip."""

    edit_requested = Signal()

    def __init__(self, current_day: int = 14, cycle_length: int = 28, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("card")
        self.current_day = current_day
        self.cycle_length = cycle_length
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(10)

        # Header: Title + Edit button
        head = QHBoxLayout()
        t = QLabel("Cycle Tracker")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:700;")
        head.addWidget(t)
        head.addStretch()
        b_edit = QPushButton("Edit")
        b_edit.setStyleSheet(
            "background:#1e293b;color:#94a3b8;border:1px solid #334155;border-radius:6px;padding:3px 9px;font-size:10px;font-weight:600;"
        )
        b_edit.clicked.connect(self.edit_requested.emit)
        head.addWidget(b_edit)
        v.addLayout(head)

        # Progress Pill: < Day 14 of 28 >
        pill_row = QHBoxLayout()
        self.day_lbl = QLabel(f"❬   Day {self.current_day} of {self.cycle_length}   ❭")
        self.day_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.day_lbl.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #ec4899,stop:1 #a855f7);"
            "color:white;border-radius:12px;padding:6px 14px;font-size:12px;font-weight:800;"
        )
        pill_row.addWidget(self.day_lbl)
        v.addLayout(pill_row)

        # Ovulation Window in 2 days banner
        self.ovul_lbl = QLabel("Ovulation Window\n<span style='color:#ec4899;font-size:13px;font-weight:800;'>in 2 days</span>")
        self.ovul_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ovul_lbl.setStyleSheet("color:#94a3b8;font-size:11px;font-weight:600;")
        v.addWidget(self.ovul_lbl)

        # Weekly Calendar Strip: S M T W T F S with dates (24..30)
        cal_box = QFrame()
        cal_box.setStyleSheet("background:#0f172a;border-radius:8px;padding:4px;")
        ch = QHBoxLayout(cal_box)
        ch.setContentsMargins(4, 4, 4, 4)
        days = [("S", "24"), ("M", "25"), ("T", "26"), ("W", "27"), ("T", "28"), ("F", "29"), ("S", "30")]
        for name, dt in days:
            col = QVBoxLayout()
            col.setSpacing(2)
            d_name = QLabel(name)
            d_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            d_name.setStyleSheet("color:#64748b;font-size:9px;font-weight:700;")
            col.addWidget(d_name)

            d_val = QLabel(dt)
            d_val.setAlignment(Qt.AlignmentFlag.AlignCenter)
            d_val.setFixedSize(22, 22)
            if dt == "27":
                d_val.setStyleSheet("background:#ec4899;color:white;border-radius:11px;font-size:10px;font-weight:800;")
            else:
                d_val.setStyleSheet("color:#cbd5e1;font-size:10px;font-weight:600;")
            col.addWidget(d_val)
            ch.addLayout(col)
        v.addWidget(cal_box)

        # Phase pills legend
        leg = QHBoxLayout()
        leg.setSpacing(6)
        for text, color in [("Period", "#ef4444"), ("Fertile", "#38bdf8"), ("Ovulation", "#ec4899"), ("Predicted", "#a855f7")]:
            lbl = QLabel(f"● {text}")
            lbl.setStyleSheet(f"color:{color};font-size:9px;font-weight:700;")
            leg.addWidget(lbl)
        leg.addStretch()
        v.addLayout(leg)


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
        tt.setStyleSheet("color:#f8fafc;font-size:10px;font-weight:700;background:transparent;")
        layout.addWidget(tt)

        self.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {start_color}44, stop:1 {end_color}66);
                border: 1px solid {start_color}88;
                border-radius: 12px;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {start_color}77, stop:1 {end_color}99);
                border-color: {start_color};
            }}
            QPushButton:pressed {{
                background: {start_color}99;
            }}
        """)
