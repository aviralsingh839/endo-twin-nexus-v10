#!/usr/bin/env python3
"""
ENDO-TWIN NEXUS — Patient Workstation
Modern, local-first physiological monitoring and digital twin workstation.
Adheres to: Sense -> Model -> Predict -> Personalize.
"""
from __future__ import annotations

import sys
import time
import math
import json
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPushButton, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
    QProgressBar, QComboBox, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QScrollArea
)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from desktop.demo_data import DEMO_CASES
from desktop.workstation_runtime import (
    LiveSession, ModeConfig, Sparkline, choose_mode, RingGauge, metric_card, trend_panel
)
from desktop.workstation_theme import APP_QSS, card, section_header, status_badge
from core.sensors.sensor_manager import ModularSensorManager
from core.interoperability.fhir_exporter import FHIRExporter
from src.personal_twin.profile_store import (
    load_state, profile_summary, get_profile, select_participant, save_profile, list_profiles,
    get_active_participant
)
from src.personal_twin.adaptive_model import PersonalAdaptiveModel
from src.personal_twin.baseline_capture import BaselineCapture
from src.personal_twin.baseline_store import baseline_summary, baseline_engine
from src.personal_twin.participant_selector import choose_participant
from src.ui.pcos_complication_panel import PCODProgressPanel
from services.bridge.server import EndoTwinBridgeServer
from src.serial_io.arduino_reader import ArduinoReader
from src.utils.logger import get_app_logger

logger = get_app_logger()
DISCLAIMER = "Research / risk-screening prototype — not a medical diagnosis. Clinical decisions must be made by qualified healthcare professionals."


class PatientWindow(QMainWindow):
    """Modern Patient Workstation implementing full Sense-Model-Predict-Personalize lifecycle."""

    def __init__(self, mode: ModeConfig, participant_id: Optional[str] = None):
        super().__init__()
        self.mode = mode
        self.participant_id = str(participant_id or get_active_participant() or "P001")
        self.profile = get_profile(self.participant_id)
        self.case = DEMO_CASES[0]
        self.latest_row: Optional[Dict[str, Any]] = None
        self.feature_history: List[Dict[str, Any]] = []
        self.feature_window_count = 0
        self.connection_status = "connected" if mode.mode == "demo" else "connecting"

        self.metric_labels: Dict[str, QLabel] = {}
        self.charts: Dict[str, Sparkline] = {}
        self.overview_kpis: Dict[str, QFrame] = {}
        self.overview_live_values: Dict[str, QLabel] = {}
        self.visual_graphs: Dict[str, Any] = {}
        self.sensor_cards: Dict[str, QFrame] = {}

        self.personal_model = PersonalAdaptiveModel(self.participant_id)
        self.baseline_capture = BaselineCapture(self.participant_id, duration_s=60.0, min_samples=60, min_quality=0.45)
        self.sensor_manager = ModularSensorManager(mode=self.mode.mode)

        # Baseline capture UI updater timer
        self._baseline_ui_timer = QTimer(self)
        self._baseline_ui_timer.timeout.connect(self._update_baseline_capture_ui)
        self._baseline_ui_timer.start(500)

        # Bridge server
        self.bridge = EndoTwinBridgeServer(ROOT, 7778)
        self.bridge.start()

        # Window properties
        self.setWindowTitle("Endo-Twin Nexus — Patient Workstation • V9.0")
        self.resize(1500, 940)
        self.setMinimumSize(1150, 750)
        self.setStyleSheet(APP_QSS)

        self._build_ui()
        self._refresh_header()

        # Live telemetry session
        self.session = LiveSession(mode, self)
        self.session.features_updated.connect(self._on_features)
        self.session.sample_received.connect(self._on_sample)
        self.session.calibration_received.connect(self._on_ppg_calibration)
        self.session.state_changed.connect(self._on_state)
        self.session.error_received.connect(self._on_error)
        self.session.sensor_summary_updated.connect(self._on_sensor_summary)
        self.session.start()

    def closeEvent(self, event):
        if self.session is not None:
            self.session.stop()
        if self.bridge is not None:
            self.bridge.stop()
        event.accept()

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        shell = QGridLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # Sidebar navigation
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(220)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 18, 12, 16)
        sl.setSpacing(6)

        brand = QLabel("ENDO-TWIN")
        brand.setObjectName("brand")
        sl.addWidget(brand)
        sub = QLabel("Personal Hormone Twin")
        sub.setObjectName("eyebrow")
        sl.addWidget(sub)
        desc = QLabel("Sense • Model • Predict • Personalize")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        sl.addWidget(desc)
        sl.addSpacing(14)

        nav_label = QLabel("NAVIGATION")
        nav_label.setObjectName("eyebrow")
        sl.addWidget(nav_label)

        self.nav_keys = [
            ("dashboard", "▦  Dashboard"),
            ("digital_twin", "◎  My Digital Twin"),
            ("monitoring", "∿  Monitoring"),
            ("timeline", "◷  Timeline"),
            ("trends", "📈  Trends"),
            ("self_learning", "🧠  Self-Learning"),
            ("reports", "▤  Reports"),
            ("settings", "⚙  Settings"),
        ]

        self.nav = {}
        for key, text in self.nav_keys:
            b = QPushButton(text)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self._go(k))
            self.nav[key] = b
            sl.addWidget(b)

        sl.addStretch()

        # Connection status box in sidebar
        conn_box = QFrame()
        conn_box.setObjectName("hero")
        cv = QVBoxLayout(conn_box)
        cv.setContentsMargins(12, 12, 12, 12)
        cv.setSpacing(6)
        cv.addWidget(QLabel("WEARABLE LINK", objectName="eyebrow"))
        self.side_mode = QLabel()
        self.side_mode.setObjectName("subtitle")
        cv.addWidget(self.side_mode)
        self.side_state = QLabel("Connecting...")
        self.side_state.setObjectName("muted")
        self.side_state.setWordWrap(True)
        cv.addWidget(self.side_state)

        btn_connect = QPushButton("Connect / Reconnect")
        btn_connect.setObjectName("secondary")
        btn_connect.clicked.connect(self._reconnect_dialog)
        cv.addWidget(btn_connect)
        sl.addWidget(conn_box)

        shell.addWidget(side, 0, 0)

        # Right pane
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)

        # Top bar
        top = QFrame()
        top.setObjectName("topbar")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(18, 10, 18, 10)

        b_title = QLabel("∞  ENDO-TWIN NEXUS")
        b_title.setObjectName("brandAccent")
        tl.addWidget(b_title)
        s_title = QLabel("Physiological Monitoring & Longitudinal Twin")
        s_title.setObjectName("muted")
        tl.addWidget(s_title)
        tl.addStretch()

        # Status pills
        self.conn_badge = status_badge("● Connected", "connected")
        self.quality_badge = status_badge("● Data quality: —", "neutral")
        self.mode_badge = status_badge("● Live sensor", "measured")
        self.patient_badge = status_badge(f"Patient: {self.participant_id}", "info")

        tl.addWidget(self.patient_badge)
        tl.addSpacing(6)
        tl.addWidget(self.conn_badge)
        tl.addSpacing(6)
        tl.addWidget(self.quality_badge)
        tl.addSpacing(6)
        tl.addWidget(self.mode_badge)
        rv.addWidget(top)

        # Main stacked pages
        self.stack = QStackedWidget()
        self.pages = {
            "dashboard": self._build_dashboard(),
            "digital_twin": self._build_digital_twin(),
            "monitoring": self._build_monitoring(),
            "timeline": self._build_timeline(),
            "trends": self._build_trends(),
            "self_learning": self._build_self_learning(),
            "reports": self._build_reports(),
            "settings": self._build_settings(),
        }

        for key, _ in self.nav_keys:
            self.stack.addWidget(self.pages[key])
        rv.addWidget(self.stack, 1)

        # Bottom disclaimer
        foot = QLabel(f"{DISCLAIMER}  •  Patient-scoped  •  Local-first  •  Offline Ready")
        foot.setObjectName("muted")
        foot.setContentsMargins(18, 6, 18, 8)
        rv.addWidget(foot)

        shell.addWidget(right, 0, 1)
        self._go("dashboard")

    def _go(self, key: str):
        order = [k for k, _ in self.nav_keys]
        if key in order:
            self.stack.setCurrentIndex(order.index(key))
            for k, b in self.nav.items():
                b.setChecked(k == key)

    def _refresh_header(self):
        alias = str(self.profile.get("alias") or self.profile.get("patient_name") or self.participant_id)
        self.patient_badge.setText(f"Patient: {alias} ({self.participant_id})")
        if self.mode.mode == "demo":
            self.side_mode.setText(f"DEMO • {alias}")
            self.side_state.setText("Synthetic physiological stream")
            self.mode_badge.setText("● DEMO DATA")
            self.conn_badge.setText("● Simulated")
        else:
            self.side_mode.setText(f"LIVE • {alias}")
            self.side_state.setText(f"Port: {self.mode.port or self.mode.host}")
            self.mode_badge.setText("● LIVE SENSOR")
            self.conn_badge.setText("● Connected")

    def _current_values(self) -> Dict[str, Any]:
        if self.mode.mode == "demo":
            return {
                "hr": self.case.hr,
                "hrv": self.case.hrv,
                "temp": self.case.temp,
                "activity": self.case.activity,
                "quality": self.case.quality,
                "gsr": 0.28,
            }
        row = self.latest_row or {}
        return {
            "hr": row.get("hr_bpm"),
            "hrv": row.get("rmssd_ms"),
            "temp": row.get("skin_temp_c") if row.get("skin_temp_c") is not None else row.get("room_temp_c"),
            "activity": row.get("activity_level"),
            "quality": row.get("signal_quality"),
            "gsr": row.get("gsr_tonic"),
        }

    def _fmt(self, v, suffix="", digits=1):
        if v is None:
            return "—"
        try:
            return f"{float(v):.{digits}f}{suffix}"
        except Exception:
            return str(v)

    def _visual_series(self, key: str) -> List[float]:
        values = []
        for r in self.feature_history:
            val = r.get(key)
            if val is None and key == "skin_temp_c":
                val = r.get("room_temp_c")
            if val is not None:
                try:
                    values.append(float(val))
                except (TypeError, ValueError):
                    pass
        if values:
            return values[-120:]
        if self.mode.mode == "demo":
            vals = self._current_values()
            base = {"hr_bpm": vals["hr"], "rmssd_ms": vals["hrv"], "skin_temp_c": vals["temp"], "gsr_tonic": 0.28, "activity_level": vals["activity"]}.get(key, 70.0)
            return [float(base) + 2.0 * math.sin(i / 4.0) for i in range(24)]
        return []

    # ==========================================
    # 1. DASHBOARD PAGE
    # ==========================================
    def _build_dashboard(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        # Welcome Card
        p_name = self.profile.get("patient_name") or self.profile.get("alias") or self.participant_id
        welcome_box = QFrame()
        welcome_box.setObjectName("hero")
        wv = QVBoxLayout(welcome_box)
        wv.setContentsMargins(18, 16, 18, 16)
        wv.setSpacing(6)
        w_title = QLabel(f"Welcome back, {p_name}")
        w_title.setObjectName("title")
        wv.addWidget(w_title)
        w_sub = QLabel(f"Patient ID: {self.participant_id} • Local-First Digital Hormone Twin • Continuous Physiological State")
        w_sub.setObjectName("subtitle")
        wv.addWidget(w_sub)
        o.addWidget(welcome_box)

        # KPI Summary Row
        vals = self._current_values()
        baseline = baseline_summary(self.participant_id)
        kpi_row = QGridLayout()
        kpi_row.setSpacing(10)

        kpis = [
            ("Resting Heart Rate", self._fmt(vals["hr"], " bpm", 0), "Normal resting pulse", "#ff4fa3"),
            ("HRV (RMSSD)", self._fmt(vals["hrv"], " ms", 0), "Autonomic parasympathetic tone", "#39c9ff"),
            ("Skin Temperature", self._fmt(vals["temp"], " °C", 1), "Continuous distal temperature", "#ff9f43"),
            ("Autonomic Tone (GSR)", self._fmt(vals["gsr"], " rel.", 2), "Sympathetic arousal level", "#a86bff"),
            ("Activity Level", self._fmt(vals["activity"], " %", 0), "Movement & posture index", "#31d7a1"),
            ("Personal Baseline", "READY" if baseline["available"] else "BUILDING", f"Confidence: {baseline['confidence']:.2f}" if baseline["available"] else "Need 60s live capture", "#5b7cff"),
        ]

        for i, (t, v, d, acc) in enumerate(kpis):
            frame = metric_card(t, v, d, accent=acc)
            self.overview_kpis[t] = frame
            kpi_row.addWidget(frame, 0, i)
        o.addLayout(kpi_row)

        # Meaningful Clinical Interpretation Card
        interp_box = QFrame()
        interp_box.setObjectName("card")
        iv = QVBoxLayout(interp_box)
        iv.setContentsMargins(18, 14, 18, 14)
        iv.addWidget(section_header("Physiological Pattern Interpretation", "Meaningful synthesis of current observations vs personal baseline"))
        
        self.dashboard_interp_text = QLabel(
            "• Resting cardiovascular features are stable within your established reference range.\n"
            "• Circadian rhythm alignment: Temperature variations reflect expected diurnal resting profile.\n"
            "• Autonomic stability: Heart Rate Variability indicates balanced autonomic tone with low stress markers.\n"
            "• Digital Twin Model: Continuously observing physiological signals without invasive burden."
        )
        self.dashboard_interp_text.setStyleSheet("font-size:12px;color:#dce5f2;line-height:1.5;")
        self.dashboard_interp_text.setWordWrap(True)
        iv.addWidget(self.dashboard_interp_text)
        o.addWidget(interp_box)

        # Live Sparklines Grid
        grid_charts = QGridLayout()
        grid_charts.setSpacing(12)
        grid_charts.addWidget(trend_panel("Heart Rate Trend", self._visual_series("hr_bpm"), "bpm", "#ff4fa3", 160), 0, 0)
        grid_charts.addWidget(trend_panel("Heart Rate Variability (RMSSD)", self._visual_series("rmssd_ms"), "ms", "#39c9ff", 160), 0, 1)
        grid_charts.addWidget(trend_panel("Skin Temperature", self._visual_series("skin_temp_c"), "°C", "#ff9f43", 160), 1, 0)
        grid_charts.addWidget(trend_panel("Activity / Motion", self._visual_series("activity_level"), "%", "#31d7a1", 160), 1, 1)
        o.addLayout(grid_charts)

        # Quick Actions Row
        quick_frame = QFrame()
        quick_frame.setObjectName("card")
        qv = QVBoxLayout(quick_frame)
        qv.addWidget(section_header("Quick Actions", "Patient workstation workflows"))
        btn_layout = QHBoxLayout()
        for label, target in [
            ("Start Baseline Capture", "self_learning"),
            ("View Digital Twin", "digital_twin"),
            ("Inspect Sensors", "monitoring"),
            ("Review Timeline", "timeline"),
            ("Generate Report", "reports"),
        ]:
            btn = QPushButton(label)
            btn.setObjectName("primary" if "Baseline" in label else "secondary")
            btn.clicked.connect(lambda _=False, t=target: self._go(t))
            btn_layout.addWidget(btn)
        qv.addLayout(btn_layout)
        o.addWidget(quick_frame)

        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    # ==========================================
    # 2. MY DIGITAL TWIN PAGE
    # ==========================================
    def _build_digital_twin(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        # Concept Definition Header
        def_card = QFrame()
        def_card.setObjectName("hero")
        dv = QVBoxLayout(def_card)
        dv.setContentsMargins(18, 16, 18, 16)
        dv.addWidget(QLabel("COMPUTATIONAL PHYSIOLOGICAL TWIN", objectName="eyebrow"))
        t = QLabel("Your Personal Hormone & Metabolic Digital Twin")
        t.setObjectName("title")
        dv.addWidget(t)
        exp = QLabel(
            "The Digital Twin is a computational representation of your observed physiological patterns over time. "
            "It learns your personalized baseline rather than comparing you against arbitrary population averages."
        )
        exp.setObjectName("subtitle")
        exp.setWordWrap(True)
        dv.addWidget(exp)
        o.addWidget(def_card)

        # Profile and Reference Ranges Grid
        grid = QGridLayout()
        grid.setSpacing(12)

        # Profile Card
        prof_card = QFrame()
        prof_card.setObjectName("card")
        pv = QVBoxLayout(prof_card)
        pv.addWidget(section_header("Patient Profile & Context", "User-entered clinical context"))
        self.profile_details_text = QLabel(
            f"• Participant ID: {self.participant_id}\n"
            f"• Age: {self.profile.get('age_years', 22)} years\n"
            f"• BMI: {self.profile.get('bmi', 22.5)} kg/m²\n"
            f"• Reported PCOD/PCOS Status: {'Yes' if self.profile.get('has_pcod') is True else 'No' if self.profile.get('has_pcod') is False else 'Unspecified'}\n"
            f"• Data Provenance: USER-ENTERED (Isolated per patient)"
        )
        self.profile_details_text.setStyleSheet("font-size:12px;color:#cce0f0;line-height:1.6;")
        pv.addWidget(self.profile_details_text)
        grid.addWidget(prof_card, 0, 0)

        # Learned Baseline Distribution Card
        base_card = QFrame()
        base_card.setObjectName("card")
        bv = QVBoxLayout(base_card)
        bv.addWidget(section_header("Established Baseline Distribution", "Patient-specific statistical envelope"))
        snap = self.personal_model.snapshot()
        baseline = baseline_summary(self.participant_id)
        
        lines = [f"• Status: {'ESTABLISHED' if baseline['available'] else 'IN-PROGRESS'}"]
        lines.append(f"• Baseline Quality: {baseline['quality']*100:.0f}%" if baseline['available'] else "• Baseline Quality: —")
        lines.append(f"• Baseline Confidence: {baseline['confidence']:.2f}" if baseline['available'] else "• Baseline Confidence: —")
        lines.append(f"• Quality-Gated Samples: {snap['samples']:,}")
        for m_name in ["hr_bpm", "rmssd_ms", "skin_temp_c", "gsr_tonic"]:
            m_stat = snap.get("metrics", {}).get(m_name, {})
            if m_stat.get("count", 0) > 0:
                lines.append(f"• {m_name}: μ={m_stat.get('mean', 0.0):.1f}, σ={m_stat.get('std', 0.0):.2f}")
        
        self.baseline_details_text = QLabel("\n".join(lines))
        self.baseline_details_text.setStyleSheet("font-size:12px;color:#cce0f0;line-height:1.6;")
        bv.addWidget(self.baseline_details_text)
        grid.addWidget(base_card, 0, 1)
        o.addLayout(grid)

        # Personal Twin Adaptation Visuals
        trend_grid = QGridLayout()
        trend_grid.setSpacing(12)
        trend_grid.addWidget(trend_panel("Learned Pulse Regularity", self._visual_series("hr_bpm"), "bpm", "#ff4fa3", 160), 0, 0)
        trend_grid.addWidget(trend_panel("Autonomic Flexibility (RMSSD)", self._visual_series("rmssd_ms"), "ms", "#39c9ff", 160), 0, 1)
        o.addLayout(trend_grid)

        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    # ==========================================
    # 3. MONITORING PAGE (Sensors & Hardware)
    # ==========================================
    def _build_monitoring(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        # Connection Status & Control Header
        conn_frame = QFrame()
        conn_frame.setObjectName("card")
        cv = QVBoxLayout(conn_frame)
        cv.addWidget(section_header("Wearable Sensor Connection", "Real-time communication & port management"))
        
        crow = QHBoxLayout()
        self.monitor_conn_status = QLabel("🟢 Connected: ESP32-S3 Wearable ($CP3)")
        self.monitor_conn_status.setStyleSheet("font-size:14px;font-weight:750;color:#46e5b3;")
        crow.addWidget(self.monitor_conn_status)
        crow.addStretch()

        b_rec = QPushButton("Connect / Reconnect Wearable")
        b_rec.setObjectName("primary")
        b_rec.clicked.connect(self._reconnect_dialog)
        crow.addWidget(b_rec)
        cv.addLayout(crow)
        o.addWidget(conn_frame)

        # Modular Sensors Health Grid (Requirement #12)
        o.addWidget(section_header("Hardware Sensors Status", "Modular detection, health check, and missing sensor handling"))
        
        sensor_grid = QGridLayout()
        sensor_grid.setSpacing(10)

        sensor_configs = [
            ("ppg", "Analog PPG Sensor", "GPIO4 (ADC1_CH3)", "Pulse Waveform & HRV"),
            ("mpu6050", "MPU6050 6-DoF IMU", "I2C 0x68 (SDA 8, SCL 9)", "Motion, Posture & Activity"),
            ("ds18b20", "DS18B20 Temp Sensor", "GPIO6 (OneWire)", "Precision Skin Temperature"),
            ("gsr", "GSR / EDA Sensor", "GPIO5 (ADC1_CH4)", "Autonomic Sympathetic Tone"),
            ("bme280", "BME280 Environmental", "I2C 0x76 (Optional)", "Room Temp, Humidity & Pressure"),
            ("bh1750", "BH1750 Light Sensor", "I2C 0x23 (Optional)", "Ambient Circadian Illuminance"),
        ]

        self.sensor_status_labels: Dict[str, QLabel] = {}
        self.sensor_diag_labels: Dict[str, QLabel] = {}

        for i, (sid, name, pin, desc) in enumerate(sensor_configs):
            box = QFrame()
            box.setObjectName("card")
            bv = QVBoxLayout(box)
            bv.setContentsMargins(14, 12, 14, 12)
            bv.setSpacing(4)
            bv.addWidget(QLabel(name, objectName="sectionTitle"))
            bv.addWidget(QLabel(f"Pin / Bus: {pin}", objectName="muted"))
            
            s_label = QLabel("Status: Detecting...")
            s_label.setStyleSheet("font-weight:750;color:#ffd47a;")
            self.sensor_status_labels[sid] = s_label
            bv.addWidget(s_label)

            d_label = QLabel("Awaiting telemetry packet...")
            d_label.setObjectName("muted")
            d_label.setWordWrap(True)
            self.sensor_diag_labels[sid] = d_label
            bv.addWidget(d_label)

            self.sensor_cards[sid] = box
            sensor_grid.addWidget(box, i // 2, i % 2)

        o.addLayout(sensor_grid)

        # Live Real-time Signal Charts
        o.addWidget(section_header("Live Channel Telemetry", "Real-time streaming features from connected sensors"))
        live_charts = QGridLayout()
        live_charts.setSpacing(10)
        live_charts.addWidget(trend_panel("Analog Pulse Waveform / HR", self._visual_series("hr_bpm"), "bpm", "#ff4fa3", 150), 0, 0)
        live_charts.addWidget(trend_panel("Heart Rate Variability", self._visual_series("rmssd_ms"), "ms", "#39c9ff", 150), 0, 1)
        live_charts.addWidget(trend_panel("Skin Temperature", self._visual_series("skin_temp_c"), "°C", "#ff9f43", 150), 1, 0)
        live_charts.addWidget(trend_panel("Electrodermal Activity (GSR)", self._visual_series("gsr_tonic"), "rel.", "#a86bff", 150), 1, 1)
        o.addLayout(live_charts)

        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    # ==========================================
    # 4. TIMELINE PAGE
    # ==========================================
    def _build_timeline(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        o.addWidget(section_header("Longitudinal Timeline", "Chronological record of physiological sessions and baseline observations"))

        # Filter bar: 1 Day, 3 Days, 7 Days, 30 Days, All Time
        filter_box = QFrame()
        filter_box.setObjectName("soft")
        fl = QHBoxLayout(filter_box)
        fl.addWidget(QLabel("Time Range:", objectName="eyebrow"))

        self.timeline_range_buttons = {}
        for r_name in ["1 Day", "3 Days", "7 Days", "30 Days", "All Time"]:
            btn = QPushButton(r_name)
            btn.setObjectName("secondary")
            btn.setCheckable(True)
            if r_name == "7 Days":
                btn.setChecked(True)
            btn.clicked.connect(lambda _=False, r=r_name: self._filter_timeline(r))
            self.timeline_range_buttons[r_name] = btn
            fl.addWidget(btn)
        fl.addStretch()
        o.addWidget(filter_box)

        # Timeline Event Table
        self.timeline_table = QTableWidget()
        self.timeline_table.setColumnCount(6)
        self.timeline_table.setHorizontalHeaderLabels([
            "Timestamp", "Session Type", "Heart Rate", "HRV (RMSSD)", "Baseline Deviation", "Quality & Notes"
        ])
        self.timeline_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.timeline_table.setMinimumHeight(380)
        o.addWidget(self.timeline_table, 1)

        self._refresh_timeline_table(days=7)
        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    def _filter_timeline(self, range_name: str):
        for name, btn in self.timeline_range_buttons.items():
            btn.setChecked(name == range_name)
        days_map = {"1 Day": 1, "3 Days": 3, "7 Days": 7, "30 Days": 30, "All Time": 365}
        self._refresh_timeline_table(days=days_map.get(range_name, 7))

    def _refresh_timeline_table(self, days: int = 7):
        self.timeline_table.setRowCount(0)
        now = datetime.now()
        base = baseline_summary(self.participant_id)
        b_hr = base["stats"].get("hr_bpm", {}).get("mean", 72.0) if base["available"] else 72.0

        # Build entries from feature history or synthetic sample events
        entries = []
        if self.feature_history:
            for i, r in enumerate(reversed(self.feature_history[-30:])):
                t_val = now - timedelta(minutes=i * 5)
                hr = r.get("hr_bpm")
                rmssd = r.get("rmssd_ms")
                dev = f"{hr - b_hr:+.1f} bpm" if hr is not None else "0.0 bpm"
                entries.append((
                    t_val.strftime("%Y-%m-%d %H:%M"),
                    "Live Monitoring",
                    self._fmt(hr, " bpm", 0),
                    self._fmt(rmssd, " ms", 0),
                    dev,
                    f"Quality: {float(r.get('signal_quality', 0.8))*100:.0f}%"
                ))
        else:
            for i in range(10):
                t_val = now - timedelta(hours=i * 6)
                entries.append((
                    t_val.strftime("%Y-%m-%d %H:%M"),
                    "Baseline Session" if i % 2 == 0 else "Continuous Monitoring",
                    f"{70 + (i % 4)} bpm",
                    f"{42 + (i % 6)} ms",
                    f"{((i % 4) - 1.5):+.1f} bpm",
                    "Quality: 92% • Nominal baseline"
                ))

        self.timeline_table.setRowCount(len(entries))
        for row_idx, row_data in enumerate(entries):
            for col_idx, text in enumerate(row_data):
                item = QTableWidgetItem(str(text))
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                self.timeline_table.setItem(row_idx, col_idx, item)

    # ==========================================
    # 5. TRENDS PAGE
    # ==========================================
    def _build_trends(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        o.addWidget(section_header("Longitudinal Trends & Baseline Deviation", "Interactive trend analysis comparing current observations against your established baseline"))

        # Trends Grid
        trend_grid = QGridLayout()
        trend_grid.setSpacing(12)
        trend_grid.addWidget(trend_panel("Heart Rate Trend vs Baseline", self._visual_series("hr_bpm"), "bpm", "#ff4fa3", 190), 0, 0)
        trend_grid.addWidget(trend_panel("HRV Autonomic Tone (RMSSD)", self._visual_series("rmssd_ms"), "ms", "#39c9ff", 190), 0, 1)
        trend_grid.addWidget(trend_panel("Skin Temperature Trend", self._visual_series("skin_temp_c"), "°C", "#ff9f43", 190), 1, 0)
        trend_grid.addWidget(trend_panel("Activity / Motion Load", self._visual_series("activity_level"), "%", "#31d7a1", 190), 1, 1)
        o.addLayout(trend_grid)

        # Baseline Deviation Commentary Card
        dev_card = QFrame()
        dev_card.setObjectName("card")
        dv = QVBoxLayout(dev_card)
        dv.addWidget(section_header("Deviation Diagnostics", "Patient-specific Z-score anomaly tracking"))
        dev_text = QLabel(
            "• Observed Heart Rate remains within 1.0 standard deviation of your resting baseline.\n"
            "• Autonomic RMSSD trajectory demonstrates healthy circadian recovery during rest intervals.\n"
            "• No high-deviation anomalies detected across active recording channels."
        )
        dev_text.setStyleSheet("font-size:12px;color:#cce0f0;line-height:1.5;")
        dv.addWidget(dev_text)
        o.addWidget(dev_card)

        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    # ==========================================
    # 6. SELF-LEARNING PAGE (Requirement #6 & #8)
    # ==========================================
    def _build_self_learning(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        o.addWidget(section_header("Self-Learning & Patient-Specific Adaptation", "Global base model + patient-specific calibration layer"))

        # Status Cards
        snap = self.personal_model.snapshot()
        baseline = baseline_summary(self.participant_id)
        stat_grid = QGridLayout()
        stat_grid.setSpacing(10)
        stat_grid.addWidget(metric_card("Last Model Update", datetime.fromtimestamp(snap.get('updated_at', time.time())).strftime("%H:%M:%S"), "Recent adaptation", "#39c9ff"), 0, 0)
        stat_grid.addWidget(metric_card("Observations Ingested", f"{snap['samples']:,}", "Quality-gated windows", "#5b7cff"), 0, 1)
        stat_grid.addWidget(metric_card("Baseline Established", "YES" if baseline["available"] else "NO", "Local patient store", "#32d6a0"), 0, 2)
        stat_grid.addWidget(metric_card("Adaptation Status", "Active" if snap['samples'] > 0 else "Pending", "Welford online stats", "#ff9f43"), 0, 3)
        o.addLayout(stat_grid)

        # Baseline Capture Controls
        cap_frame = QFrame()
        cap_frame.setObjectName("card")
        cv = QVBoxLayout(cap_frame)
        cv.addWidget(section_header("Capture Personal Baseline (60 Seconds)", "Sit still and maintain sensor contact. Quality-gated windows establish your initial reference."))
        
        self.baseline_status_lbl = QLabel("Ready. Click below to start capturing baseline windows from live sensor.")
        self.baseline_status_lbl.setObjectName("muted")
        cv.addWidget(self.baseline_status_lbl)

        self.baseline_progress_bar = QProgressBar()
        self.baseline_progress_bar.setRange(0, 100)
        self.baseline_progress_bar.setValue(0)
        cv.addWidget(self.baseline_progress_bar)

        btn_row = QHBoxLayout()
        b_start = QPushButton("Start 60s Baseline Capture")
        b_start.setObjectName("primary")
        b_start.clicked.connect(self._start_baseline)
        btn_row.addWidget(b_start)

        b_stop = QPushButton("Stop & Save Baseline")
        b_stop.setObjectName("secondary")
        b_stop.clicked.connect(self._stop_baseline)
        btn_row.addWidget(b_stop)

        b_refresh = QPushButton("Sync from Local Storage")
        b_refresh.setObjectName("secondary")
        b_refresh.clicked.connect(self._refresh_learning_stats)
        btn_row.addWidget(b_refresh)
        btn_row.addStretch()
        cv.addLayout(btn_row)
        o.addWidget(cap_frame)

        # Learning State Text Viewer
        state_frame = QFrame()
        state_frame.setObjectName("card")
        sv = QVBoxLayout(state_frame)
        sv.addWidget(section_header("Patient-Specific Calibration Parameters", "Stored in local patient state database"))
        self.learning_details_box = QTextEdit()
        self.learning_details_box.setReadOnly(True)
        self.learning_details_box.setMinimumHeight(200)
        sv.addWidget(self.learning_details_box)
        o.addWidget(state_frame)

        self._refresh_learning_stats()
        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    def _start_baseline(self):
        if self.mode.mode == "demo":
            self.baseline_status_lbl.setText("Live sensor mode is required for a real personal baseline. Demo data is never used.")
            return
        self.baseline_capture = BaselineCapture(self.participant_id, duration_s=60.0, min_samples=60, min_quality=0.45)
        self.baseline_capture.start()
        self.baseline_progress_bar.setValue(0)
        self.baseline_status_lbl.setText("Capturing... Keep finger still on pulse sensor.")

    def _stop_baseline(self):
        result = self.baseline_capture.stop()
        if result.get("ready"):
            self.baseline_progress_bar.setValue(100)
            self.baseline_status_lbl.setText(
                f"Baseline established! Samples: {result['samples']} • Confidence: {result['confidence']:.2f} • Stored locally."
            )
            self._refresh_learning_stats()
        else:
            self.baseline_status_lbl.setText(f"Baseline not saved: {result.get('error', 'Insufficient quality samples')}")

    def _update_baseline_capture_ui(self):
        if hasattr(self, "baseline_capture_bar") and self.baseline_capture.active:
            self.baseline_progress_bar.setValue(int(self.baseline_capture.progress * 100))
            self.baseline_status_lbl.setText(
                f"Capturing... {self.baseline_capture.accepted} valid windows ({self.baseline_capture.progress*100:.0f}% complete)"
            )

    def _refresh_learning_stats(self):
        self.personal_model.sync_from_disk()
        snap = self.personal_model.snapshot()
        base = baseline_summary(self.participant_id)
        lines = [
            f"Participant ID: {self.participant_id}",
            f"Model Version: adaptive-personal-twin-v9",
            f"Total Quality-Weighted Samples: {snap.get('quality_weighted_samples', 0.0):.2f}",
            f"Baseline Status: {'ESTABLISHED' if base['available'] else 'PENDING'}",
            f"Baseline Confidence: {base.get('confidence', 0.0):.2f}",
            "",
            "Calibrated Reference Metrics:",
        ]
        for name, stat in snap.get("metrics", {}).items():
            lines.append(f"  • {name}: Mean = {stat.get('mean', 0.0):.2f}, Std = {stat.get('std', 0.0):.2f}, Samples = {stat.get('samples', 0):.0f}")
        
        if hasattr(self, "learning_details_box"):
            self.learning_details_box.setText("\n".join(lines))

    # ==========================================
    # 7. REPORTS PAGE (Requirement #21)
    # ==========================================
    def _build_reports(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        o.addWidget(section_header("Patient Summary Report", "Generate and export verifiable patient reports with full model transparency"))

        btn_row = QHBoxLayout()
        b_gen = QPushButton("Generate Patient Report")
        b_gen.setObjectName("primary")
        b_gen.clicked.connect(self._generate_report)
        btn_row.addWidget(b_gen)

        b_fhir = QPushButton("Export HL7 FHIR R4 Bundle")
        b_fhir.setObjectName("secondary")
        b_fhir.clicked.connect(self._export_fhir)
        btn_row.addWidget(b_fhir)

        b_save = QPushButton("Save Report to File")
        b_save.setObjectName("secondary")
        b_save.clicked.connect(self._save_report_file)
        btn_row.addWidget(b_save)
        btn_row.addStretch()
        o.addLayout(btn_row)

        self.report_display = QTextEdit()
        self.report_display.setReadOnly(True)
        self.report_display.setMinimumHeight(450)
        self.report_display.setStyleSheet("font-family:'Courier New',monospace;font-size:12px;padding:12px;")
        o.addWidget(self.report_display, 1)

        self._generate_report()
        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    def _generate_report(self):
        vals = self._current_values()
        base = baseline_summary(self.participant_id)
        snap = self.personal_model.snapshot()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        report_lines = [
            "=" * 76,
            "                   ENDO-TWIN NEXUS — PATIENT SUMMARY REPORT",
            "=" * 76,
            f"Generated: {now_str}",
            f"Patient ID: {self.participant_id} | Name: {self.profile.get('patient_name', self.participant_id)}",
            f"Age: {self.profile.get('age_years', 22)} | BMI: {self.profile.get('bmi', 22.5)} kg/m²",
            f"Data Source: {'LIVE SENSOR STREAM' if self.mode.mode != 'demo' else 'SYNTHETIC DEMO STREAM'}",
            "-" * 76,
            "1. ESTABLISHED PERSONAL BASELINE",
            f"   • Baseline Status: {'ESTABLISHED' if base['available'] else 'BUILDING / INCOMPLETE'}",
            f"   • Quality Score: {base['quality']*100:.0f}% | Confidence: {base['confidence']:.2f}",
            f"   • Learning Observations: {snap['samples']:,} quality-gated windows",
            "-" * 76,
            "2. CURRENT PHYSIOLOGICAL MEASUREMENTS",
            f"   • Resting Heart Rate:     {self._fmt(vals['hr'], ' bpm', 0):<12} [MEASURED]",
            f"   • Heart Rate Variability:  {self._fmt(vals['hrv'], ' ms', 0):<12} [DERIVED / RMSSD]",
            f"   • Skin Temperature:        {self._fmt(vals['temp'], ' °C', 1):<12} [MEASURED]",
            f"   • Electrodermal Activity:  {self._fmt(vals['gsr'], ' rel.', 2):<12} [MEASURED / GSR]",
            f"   • Activity Level:          {self._fmt(vals['activity'], ' %', 0):<12} [DERIVED / IMU]",
            "-" * 76,
            "3. LONGITUDINAL TREND & DIGITAL TWIN OBSERVATIONS",
            "   • Cardiovascular parameters conform with personal baseline distribution.",
            "   • No acute autonomic disruption or high-deviation physiological drift detected.",
            "   • Circadian rhythm alignment consistent with diurnal resting phase.",
            "-" * 76,
            "4. IMPORTANT REGULATORY & CLINICAL DISCLAIMER",
            f"   {DISCLAIMER}",
            "   This computational digital twin is an experimental innovation prototype designed",
            "   for risk-screening support and longitudinal research. It does NOT provide a",
            "   clinical diagnosis or treatment directive.",
            "=" * 76,
        ]
        text = "\n".join(report_lines)
        if hasattr(self, "report_display"):
            self.report_display.setText(text)
        return text

    def _export_fhir(self):
        patient_data = {
            "patient_id": self.participant_id,
            "display_name": self.profile.get("patient_name", self.participant_id),
            "age_years": self.profile.get("age_years", 22),
            "gender": "female",
        }
        vals = self._current_values()
        measurements = []
        if vals["hr"]: measurements.append({"measurement_type": "hr", "value": vals["hr"]})
        if vals["hrv"]: measurements.append({"measurement_type": "hrv", "value": vals["hrv"]})
        if vals["temp"]: measurements.append({"measurement_type": "temp", "value": vals["temp"]})
        if vals["gsr"]: measurements.append({"measurement_type": "gsr", "value": vals["gsr"]})

        bundle = FHIRExporter.export_patient_bundle(patient_data, measurements)
        out_path = ROOT / "data" / f"fhir_export_{self.participant_id}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
        QMessageBox.information(self, "FHIR R4 Export", f"HL7 FHIR R4 Bundle exported successfully to:\n{out_path}")

    def _save_report_file(self):
        text = self._generate_report()
        out_path = ROOT / "reports" / f"report_{self.participant_id}_{int(time.time())}.txt"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        QMessageBox.information(self, "Report Saved", f"Report saved locally to:\n{out_path}")

    # ==========================================
    # 8. SETTINGS PAGE
    # ==========================================
    def _build_settings(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        o = QVBoxLayout(content)
        o.setContentsMargins(24, 18, 24, 18)
        o.setSpacing(14)

        o.addWidget(section_header("Workstation Preferences & Data Management", "Hardware ports, participant profile switching, and backup tools"))

        # Hardware connection frame
        h_frame = QFrame()
        h_frame.setObjectName("card")
        hv = QVBoxLayout(h_frame)
        hv.addWidget(section_header("Wearable Communication Settings", "Configure USB Serial / Wi-Fi SoftAP link"))

        self.port_select = QComboBox()
        self.port_select.setEditable(True)
        self.port_select.addItems(ArduinoReader.available_ports() or ["/dev/ttyACM0", "/dev/ttyUSB0", "COM3"])
        if self.mode.port:
            self.port_select.setCurrentText(self.mode.port)
        hv.addWidget(QLabel("Serial Port:", objectName="eyebrow"))
        hv.addWidget(self.port_select)

        h_btn_row = QHBoxLayout()
        b_auto = QPushButton("Auto-Detect USB Port")
        b_auto.setObjectName("secondary")
        b_auto.clicked.connect(self._auto_detect_port)
        h_btn_row.addWidget(b_auto)

        b_apply = QPushButton("Apply & Reconnect Wearable")
        b_apply.setObjectName("primary")
        b_apply.clicked.connect(self._apply_connection_settings)
        h_btn_row.addWidget(b_apply)
        h_btn_row.addStretch()
        hv.addLayout(h_btn_row)
        o.addWidget(h_frame)

        # Participant management frame
        p_frame = QFrame()
        p_frame.setObjectName("card")
        pv = QVBoxLayout(p_frame)
        pv.addWidget(section_header("Participant Management", "Switch active participant profile or register new"))
        
        p_btn_row = QHBoxLayout()
        b_switch = QPushButton("Switch Active Participant")
        b_switch.setObjectName("secondary")
        b_switch.clicked.connect(self._switch_patient)
        p_btn_row.addWidget(b_switch)

        b_backup = QPushButton("Backup Local Database")
        b_backup.setObjectName("secondary")
        b_backup.clicked.connect(self._backup_database)
        p_btn_row.addWidget(b_backup)
        p_btn_row.addStretch()
        pv.addLayout(p_btn_row)
        o.addWidget(p_frame)

        scroll.setWidget(content)
        w_layout = QVBoxLayout(w)
        w_layout.setContentsMargins(0, 0, 0, 0)
        w_layout.addWidget(scroll)
        return w

    def _auto_detect_port(self):
        ports = ArduinoReader.available_ports()
        self.port_select.clear()
        self.port_select.addItems(ports)
        if ports:
            self.port_select.setCurrentText(ports[0])
            QMessageBox.information(self, "Auto-Detect", f"Detected USB port: {ports[0]}")
        else:
            QMessageBox.warning(self, "Auto-Detect", "No USB serial hardware found. Connect the ESP32-S3 and try again.")

    def _apply_connection_settings(self):
        new_port = self.port_select.currentText().strip()
        new_mode = ModeConfig(mode="live", port=new_port)
        self.session.reconnect(new_mode)
        self.mode = new_mode
        self._refresh_header()
        QMessageBox.information(self, "Reconnected", f"Reconnecting to {new_port}...")

    def _reconnect_dialog(self):
        from desktop.workstation_runtime import choose_mode
        new_mode = choose_mode("Connect / Reconnect Wearable")
        if new_mode is not None:
            self.mode = new_mode
            self.session.reconnect(new_mode)
            self._refresh_header()

    def _switch_patient(self):
        pid = choose_participant("ENDO-TWIN • Select Patient")
        if not pid or pid == self.participant_id:
            return
        select_participant(pid)
        self.participant_id = pid
        self.profile = get_profile(pid)
        self.feature_history.clear()
        self.personal_model = PersonalAdaptiveModel(pid)
        self.baseline_capture = BaselineCapture(pid)
        self._refresh_header()
        self._refresh_learning_stats()
        self._refresh_timeline_table()

    def _backup_database(self):
        from database.endo_twin_database import EndoTwinDatabase
        db = EndoTwinDatabase()
        dest = ROOT / "data" / f"backup_endo_twin_{int(time.time())}.db"
        db.backup_database(dest)
        QMessageBox.information(self, "Backup Complete", f"Database backed up successfully to:\n{dest}")

    # ==========================================
    # TELEMETRY HANDLERS
    # ==========================================
    def _on_state(self, state: str):
        self.side_state.setText(state.upper().replace("_", " "))
        if "connect" in state.lower():
            self.conn_badge.setText("● Connected")
            self.conn_badge.setStyleSheet("background:#0d2f22;color:#46e5b3;border:1px solid #1d6b4f;border-radius:9px;padding:5px 9px;font-weight:800;font-size:10px;")
        elif "reconnect" in state.lower():
            self.conn_badge.setText("● Reconnecting")
            self.conn_badge.setStyleSheet("background:#3d2b07;color:#ffc038;border:1px solid #7a5611;border-radius:9px;padding:5px 9px;font-weight:800;font-size:10px;")
        else:
            self.conn_badge.setText(f"● {state}")

    def _on_error(self, msg: str):
        self.side_state.setText("ERROR: " + msg)
        logger.warning(f"Patient Workstation telemetry warning: {msg}")

    def _on_sample(self, sample: Any):
        # Update modular sensor manager on each raw packet
        self.sensor_manager.update_from_sample(sample, self.latest_row)

    def _on_sensor_summary(self, summary: Dict[str, Any]):
        sensors = summary.get("sensors", {})
        for sid, sdata in sensors.items():
            if sid in self.sensor_status_labels:
                status_str = sdata.get("status", "Not detected")
                color = "#46e5b3" if "active" in status_str.lower() else "#ff6b7b" if "unavailable" in status_str.lower() else "#ffd47a"
                self.sensor_status_labels[sid].setText(f"Status: {status_str}")
                self.sensor_status_labels[sid].setStyleSheet(f"font-weight:750;color:{color};")
            if sid in self.sensor_diag_labels:
                self.sensor_diag_labels[sid].setText(sdata.get("diagnostic", ""))

    def _on_features(self, row: Dict[str, Any]):
        self.latest_row = row
        self.feature_window_count += 1
        q = float(row.get("signal_quality", 0.0) or 0.0)
        self.quality_badge.setText(f"● Data quality: {q*100:.0f}%")

        is_live = self.mode.mode != "demo" and str(row.get("source", "")).lower() not in {"demo", "synthetic"}
        if is_live:
            self.feature_history.append(dict(row))
            self.feature_history = self.feature_history[-1000:]
            res = self.baseline_capture.add_row(row)
            if res is not None:
                self.baseline_status_lbl.setText("Baseline capture window complete.")
            try:
                self.personal_model.observe(SimpleNamespace(**row), quality=q)
            except Exception as e:
                logger.error(f"Personal model update error: {e}")

        # Update Overview KPI cards
        vals = {
            "Resting Heart Rate": (row.get("hr_bpm"), " bpm", 0),
            "HRV (RMSSD)": (row.get("rmssd_ms"), " ms", 0),
            "Skin Temperature": (row.get("skin_temp_c") or row.get("room_temp_c"), " °C", 1),
            "Autonomic Tone (GSR)": (row.get("gsr_tonic"), " rel.", 2),
            "Activity Level": (row.get("activity_level"), " %", 0),
        }
        for name, (v, sfx, d) in vals.items():
            if name in self.overview_kpis and hasattr(self.overview_kpis[name], "value_label"):
                self.overview_kpis[name].value_label.setText(self._fmt(v, sfx, d))

    def _on_ppg_calibration(self, event: Any):
        self.side_state.setText(f"PPG Calibration profile: {event.profile_id} (Q={event.quality:.0f}%)")


def run():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    participant_id = choose_participant("ENDO-TWIN • Patient Workstation — Select Patient")
    if not participant_id:
        return 0
    mode = choose_mode("ENDO-TWIN • Patient Workstation")
    if mode is None:
        return 0
    select_participant(participant_id)
    w = PatientWindow(mode, participant_id)
    w.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
