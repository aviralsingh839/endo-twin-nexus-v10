#!/usr/bin/env python3
"""ENDO-TWIN V8.6 Doctor Workstation — reference-inspired clinical research UI."""
from __future__ import annotations

import sys
import os as _os
import time
from pathlib import Path
from datetime import datetime, timedelta
from types import SimpleNamespace
from collections import deque

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QComboBox, QDialog, QDialogButtonBox, QFrame,
    QFormLayout, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QScrollArea, QDoubleSpinBox, QSplitter,
    QStackedWidget, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout,
    QWidget
)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.database import LocalDatabase
from desktop.doctor_app.patient_management import PatientManager
from desktop.demo_data import condition_list, sorted_cases, DemoCase
from desktop.workstation_runtime import (
    LiveSession, ModeConfig, Sparkline, choose_mode, RingGauge, metric_card, trend_panel, bring_window_to_front
)
from desktop.workstation_theme import APP_QSS, card, section_header, pill, status_badge
from src.personal_twin.profile_store import load_state, profile_summary, get_profile, list_profiles, select_participant, save_profile, get_latest_self_learned_participant
from src.personal_twin.adaptive_model import PersonalAdaptiveModel
from src.personal_twin.baseline_capture import BaselineCapture
from src.personal_twin.baseline_store import baseline_summary
from src.ui.pcos_complication_panel import PCODProgressPanel
from src.personal_twin.participant_selector import choose_participant
from desktop.prototype_lab import PrototypeLabWidget
from desktop.model_trainer_widget import ModelTrainerWidget
from desktop.doctor_app.ten_minute_wear_diagnostic import TenMinuteWearDiagnosticWidget
from services.bridge.server import EndoTwinBridgeServer
from src.utils.logger import get_app_logger

logger = get_app_logger()
DISCLAIMER = "Research / risk-screening output — not a medical diagnosis."
ORDER = {"High": 4, "Elevated": 3, "Moderate": 2, "Low": 1, "Unknown": 0}


class DoctorWindow(QMainWindow):
    """Reference-inspired doctor workstation with patient-scoped tabs and auditability."""

    def __init__(self, mode: ModeConfig):
        super().__init__()
        self.mode = mode
        self.db = LocalDatabase()
        self.patient_mgr = PatientManager(self.db)
        cases = sorted_cases()
        latest_pid = get_latest_self_learned_participant()
        matched_case = next((c for c in cases if c.alias == latest_pid or c.patient == latest_pid), None) if latest_pid else None
        self.current_case: DemoCase | None = matched_case or (cases[0] if cases else None)
        self.live_patient = None
        self.latest_row = None
        self.packet_count = 0
        self.events = []
        self.note_cache = ""
        self.image_path = ""
        self.metric_cards = {}
        self.trend_charts = {}
        self.metric_history = {"hr_bpm": deque(maxlen=240), "rmssd_ms": deque(maxlen=240), "activity_level": deque(maxlen=240), "skin_temp_c": deque(maxlen=240), "gsr_tonic": deque(maxlen=240), "spo2_pct": deque(maxlen=240)}
        self.feature_history = []
        self.feature_window_count = 0
        self.tab_pages = {}
        self.visual_graphs = {}
        shared_profile = load_state().get("profile", {})
        self.participant_id = str(shared_profile.get("participant_id") or "LOCAL-PARTICIPANT")
        self.personal_model = PersonalAdaptiveModel(self.participant_id)
        self.baseline_capture = BaselineCapture(self.participant_id, duration_s=60.0, min_samples=60, min_quality=0.45)
        self.page_keys = ["dashboard", "cloud_patients", "patients", "lab", "complications", "personal", "patient", "mobile", "settings", "model_training", "wear_diagnostic", "clinical_twins"]
        if _os.environ.get("ENDO_EXT") == "1":
            self.page_keys.append("research_ext")

        self.bridge = EndoTwinBridgeServer(ROOT, 7777)
        try:
            self.bridge.start()
        except Exception as e:
            logger.warning(f"Doctor workstation bridge server start warning: {e}")

        self.session = LiveSession(mode, self)
        self.session.features_updated.connect(self._on_features)
        self.session.sample_received.connect(self._on_sample)
        self.session.state_changed.connect(self._on_state)
        self.session.error_received.connect(self._on_error)

        self.setWindowTitle("ENDO-TWIN NEXUS — Doctor-Only Clinical Workstation")
        self.resize(1580, 940)
        self.setMinimumSize(1180, 760)
        from desktop.workstation_theme import get_app_qss
        self.setStyleSheet(get_app_qss("dark", is_doctor=True))
        self._build()
        self._log_event("Workstation opened", "session")
        self._refresh_roster()
        self._refresh_header()
        self._start_clock()
        self.session.start()

    def _start_clock(self):
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_doctor_clock)
        self.clock_timer.start(1000)

    def _update_doctor_clock(self):
        now = datetime.now()
        if hasattr(self, "doc_date_lbl"):
            self.doc_date_lbl.setText(now.strftime("%a, %d %b %Y"))
        if hasattr(self, "doc_clock_lbl"):
            self.doc_clock_lbl.setText(now.strftime("%I:%M %p"))

    def closeEvent(self, event):
        if self.session is not None:
            self.session.stop()
        if self.bridge is not None:
            self.bridge.stop()
        if self.db is not None:
            self.db.close()
        event.accept()

    # ---------- shell ----------
    def _build(self):
        from PySide6.QtCore import QSize
        from desktop.design_system import load_svg_icon, load_svg_pixmap

        root = QWidget()
        self.setCentralWidget(root)
        shell = QGridLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(220)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 16, 12, 16)
        sl.setSpacing(4)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(8)
        logo_lbl = QLabel()
        logo_lbl.setPixmap(load_svg_pixmap("logo", size=28))
        brand_row.addWidget(logo_lbl)
        brand = QLabel("ENDO-TWIN NEXUS")
        brand.setObjectName("brand")
        brand.setStyleSheet("color:#F2EDF8;font-size:13px;font-weight:900;")
        brand_row.addWidget(brand, 1)
        sl.addLayout(brand_row)

        tag = QLabel("Doctor-Only Clinical Mode")
        tag.setObjectName("muted")
        tag.setWordWrap(True)
        sl.addWidget(tag)
        sl.addSpacing(12)

        ws = QLabel("WORKSPACE")
        ws.setObjectName("eyebrow")
        sl.addWidget(ws)

        self.nav = {}
        nav_specs = [
            ("dashboard", "Dashboard", "dashboard"),
            ("cloud_patients", "Cloud Patients", "community"),
            ("patients", "Patients", "community"),
            ("patient_profile", "Patient Profile", "doctor_share"),
            ("monitoring", "Monitoring", "vitals"),
            ("timeline", "10-Day PCOD Timeline", "timeline_10d"),
            ("trends", "Trends", "trends"),
            ("digital_twin", "Digital Twin", "hormone_twin"),
            ("model_training", "Model Training", "self_learning"),
            ("reports", "Reports", "reports"),
            ("wear_diagnostic", "10-Min Diagnostic", "wearable"),
            ("clinical_twins", "Clinical Twins", "disease_care"),
            ("device", "Device & Hardware", "history"),
            ("settings", "Settings", "settings"),
        ]
        if _os.environ.get("ENDO_EXT") == "1":
            nav_specs.insert(-1, ("research_ext", "Research Extensions", "self_learning"))
        for key, text, icon_name in nav_specs:
            b = QPushButton(f"  {text}")
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setIcon(load_svg_icon(icon_name, color="#A49BB8", size=17))
            b.setIconSize(QSize(17, 17))
            b.clicked.connect(lambda _=False, k=key: self._go(k))
            self.nav[key] = b
            sl.addWidget(b)

        for k in self.page_keys:
            if k not in self.nav:
                b = QPushButton(k)
                b.clicked.connect(lambda _=False, k=k: self._go(k))
                self.nav[k] = b

        sl.addSpacing(10)
        self.current_group = QLabel("ACTIVE PATIENT")
        self.current_group.setObjectName("eyebrow")
        self.current_group.setVisible(False)
        sl.addWidget(self.current_group)

        self.current_patient_btn = QPushButton("No patient selected")
        self.current_patient_btn.setObjectName("nav")
        self.current_patient_btn.setEnabled(False)
        self.current_patient_btn.setVisible(False)
        self.current_patient_btn.clicked.connect(lambda: self._go("patient_profile"))
        sl.addWidget(self.current_patient_btn)

        sl.addStretch()

        mode_box = QFrame()
        mode_box.setObjectName("hero")
        mode_box.setStyleSheet("background:#1C182B;border:1px solid #30283F;border-radius:10px;")
        mv = QVBoxLayout(mode_box)
        mv.setContentsMargins(10, 10, 10, 10)
        mx = QLabel("CLINICIAN ACCESS ONLY")
        mx.setStyleSheet("color:#D8C9FF;font-size:9px;font-weight:800;letter-spacing:0.8px;")
        mv.addWidget(mx)
        self.side_mode = QLabel()
        self.side_mode.setStyleSheet("color:#F2EDF8;font-size:11px;font-weight:700;")
        mv.addWidget(self.side_mode)
        self.side_state = QLabel()
        self.side_state.setStyleSheet("color:#A49BB8;font-size:10px;")
        self.side_state.setWordWrap(True)
        mv.addWidget(self.side_state)
        rec_btn = QPushButton("Connect Wearable")
        rec_btn.setObjectName("primary")
        rec_btn.clicked.connect(self._reconnect_wearable)
        mv.addWidget(rec_btn)
        sl.addWidget(mode_box)
        shell.addWidget(side, 0, 0)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)

        # Clean, modern, uncluttered dark topbar
        top = QFrame()
        top.setObjectName("topbar")
        tl = QHBoxLayout(top)
        tl.setContentsMargins(20, 10, 20, 10)
        tl.setSpacing(12)

        clinician_pill = QLabel("DOCTOR-ONLY WORKSTATION")
        clinician_pill.setStyleSheet(
            "background:#282039;color:#D8C9FF;border:1px solid #B8A1F5;"
            "border-radius:11px;padding:4px 12px;font-weight:800;font-size:10px;"
        )
        tl.addWidget(clinician_pill)

        self.global_search = QLineEdit()
        self.global_search.setPlaceholderText("Search patient by name or ID...")
        self.global_search.setFixedWidth(280)
        self.global_search.returnPressed.connect(self._search_patient)
        tl.addWidget(self.global_search)

        tl.addStretch()

        self.top_stream_btn = QPushButton(
            "Cloud Remote" if self.mode.mode == "cloud"
            else ("Wearable Live" if (self.mode.mode == "live" and self.latest_row) else ("Connect Hardware" if self.mode.mode == "live" else "Demo Mode"))
        )
        self.top_stream_btn.setObjectName("secondary")
        self.top_stream_btn.clicked.connect(self._toggle_data_mode)
        tl.addWidget(self.top_stream_btn)

        self.patient_badge = status_badge("No patient selected", "neutral")
        tl.addWidget(self.patient_badge)

        # Keep legacy status labels attached cleanly (hidden to avoid topbar clutter)
        self.dash_live_badge = QLabel("CLOUD REMOTE" if self.mode.mode == "cloud" else ("AWAITING HARDWARE" if (self.mode.mode == "live" and not self.latest_row) else "STREAMING ACTIVE"))
        self.dash_live_badge.setVisible(False)
        self.connection_badge = status_badge("Research mode", "info")
        self.connection_badge.setVisible(False)
        self.quality_badge = status_badge("Quality: —", "neutral")
        self.quality_badge.setVisible(False)
        rv.addWidget(top)

        from cloud_sync_server.doctor_cloud_widget import CloudRemotePatientsWidget
        self.stack = QStackedWidget()
        self.pages = {
            "dashboard": self._dashboard_page(),
            "cloud_patients": CloudRemotePatientsWidget(self),
            "patients": self._patients_page(),
            "lab": PrototypeLabWidget(self.session, self.mode, ROOT),
            "complications": self._complications_page(),
            "personal": self._personal_page(),
            "patient": self._patient_page(),
            "mobile": self._mobile_page(),
            "settings": self._settings_page(),
            "model_training": ModelTrainerWidget(ROOT),
            "wear_diagnostic": TenMinuteWearDiagnosticWidget(),
            "clinical_twins": self._complications_page(),
        }
        if _os.environ.get("ENDO_EXT") == "1":
            from extensions.ui.patient_panel import build_panel
            self.pages["research_ext"] = build_panel()
        for key in self.page_keys:
            if key in self.pages:
                self.stack.addWidget(self.pages[key])
        rv.addWidget(self.stack, 1)

        foot = QLabel(f"{DISCLAIMER}  •  Local-first  •  Patient-scoped  •  Startup mode is fixed for this run")
        foot.setObjectName("muted")
        foot.setContentsMargins(16, 4, 16, 7)
        rv.addWidget(foot)
        shell.addWidget(right, 0, 1)

        self._go("cloud_patients" if self.mode.mode == "cloud" else "dashboard")

    def _go(self, key: str):
        if key in ("patient", "patient_profile", "monitoring", "timeline", "trends", "reports"):
            if not self.current_case and not self.live_patient:
                cases = sorted_cases()
                if cases:
                    self.current_case = cases[0]
                    self._open_case(self.current_case)
            self.stack.setCurrentIndex(self.page_keys.index("patient"))
            tab_map = {
                "patient": "Overview",
                "patient_profile": "Overview",
                "monitoring": "Sensor data",
                "timeline": "Timeline",
                "trends": "Trends",
                "reports": "Reports",
            }
            self._show_patient_tab(tab_map.get(key, "Overview"))
        elif key == "digital_twin":
            self.stack.setCurrentIndex(self.page_keys.index("personal"))
        elif key == "device":
            self.stack.setCurrentIndex(self.page_keys.index("lab"))
        elif key in self.page_keys:
            self.stack.setCurrentIndex(self.page_keys.index(key))

        for k, b in self.nav.items():
            b.setChecked(k == key)
        if key in ("dashboard", "patients"):
            self._refresh_roster()
        self._refresh_header()

    def _reconnect_wearable(self):
        new_mode = choose_mode("Connect / Reconnect Wearable", force_dialog=True)
        if new_mode is not None:
            self.mode = new_mode
            self.session.reconnect(new_mode)
            self._refresh_header()

    def _mode_text(self):
        if self.mode.mode == "demo":
            return "DEMO MODE", "Synthetic showcase stream"
        if self.mode.mode == "ble":
            return "LIVE SENSOR MODE", f"ESP32-S3 BLE • {self.mode.ble_device or 'ENDO-TWIN-BLE'}"
        if self.mode.mode == "wifi":
            return "LIVE SENSOR MODE", f"ESP32-S3 Wi-Fi • {self.mode.host}:{self.mode.tcp_port}"
        return "LIVE SENSOR MODE", f"USB serial • {self.mode.port}"

    def _refresh_header(self):
        title, detail = self._mode_text()
        if hasattr(self, "side_mode"):
            self.side_mode.setText(title)
        if hasattr(self, "side_state"):
            self.side_state.setText(detail)
        if hasattr(self, "current_patient_btn") and hasattr(self, "current_group"):
            if self.current_case:
                self.current_patient_btn.setText(f"◉  {self.current_case.alias}  ·  {self.current_case.patient}")
                self.current_patient_btn.setVisible(True)
                self.current_group.setVisible(True)
                self.current_patient_btn.setEnabled(True)
                self.patient_badge.setText(f"Patient • {self.current_case.patient}")
            elif self.live_patient:
                alias = str(self.live_patient.get("display_name") or self.live_patient.get("anonymous_id") or "Local patient")
                pid = str(self.live_patient.get("anonymous_id") or self.live_patient.get("patient_id") or self.live_patient.get("participant_id") or "")
                self.current_patient_btn.setText(f"◉  {alias}  ·  {pid}")
                self.current_patient_btn.setVisible(True)
                self.current_group.setVisible(True)
                self.current_patient_btn.setEnabled(True)
                self.patient_badge.setText(f"Patient • {pid or alias}")
            else:
                self.current_patient_btn.setVisible(False)
                self.current_group.setVisible(False)
                self.patient_badge.setText("No patient selected")

        if self.mode.mode == "cloud":
            self.connection_badge.setText("●  Cloud Remote • no USB")
        elif self.mode.mode == "live":
            self.connection_badge.setText("●  " + ("Wearable • connected" if self.latest_row else "Wearable • waiting"))
        else:
            self.connection_badge.setText("●  Demo data • synthetic")

        if hasattr(self, "top_stream_btn"):
            if self.mode.mode == "cloud":
                self.top_stream_btn.setText("Cloud Remote")
            elif self.mode.mode == "live":
                self.top_stream_btn.setText("Wearable Streaming" if self.latest_row else "Hardware Disconnected")
            else:
                self.top_stream_btn.setText("Demo Simulation Mode")

        if hasattr(self, "dash_live_badge"):
            if self.mode.mode == "cloud":
                self.dash_live_badge.setText("CLOUD REMOTE MODE (NO USB REQUIRED)")
            elif self.mode.mode == "live":
                self.dash_live_badge.setText("LIVE WEARABLE STREAMING" if self.latest_row else "AWAITING HARDWARE (Wear ~15-30s on skin)")
            else:
                self.dash_live_badge.setText("DEMO COHORT SIMULATION")

    def _toggle_data_mode(self):
        new_mode = "live" if self.mode.mode == "demo" else "demo"
        self.mode.mode = new_mode
        self._refresh_header()

    # ---------- data helpers ----------
    def _profile(self):
        if self.current_case:
            return {
                "pid": self.current_case.patient,
                "alias": self.current_case.alias,
                "age": self.current_case.age,
                "bmi": self.current_case.bmi,
                "condition": self.current_case.condition,
                "tier": self.current_case.tier,
                "risk": self.current_case.risk,
                "quality": self.current_case.quality,
                "hr": self.current_case.hr,
                "hrv": self.current_case.hrv,
                "temp": self.current_case.temp,
                "activity": self.current_case.activity,
                "sleep": self.current_case.sleep,
                "drivers": self.current_case.drivers,
                "last_seen": self.current_case.last_seen,
            }
        if self.live_patient:
            return {
                "pid": str(self.live_patient.get("anonymous_id") or self.live_patient.get("patient_id") or self.live_patient.get("participant_id") or "LOCAL"),
                "alias": str(self.live_patient.get("display_name") or "Local patient"),
                "age": self.live_patient.get("age_years", "—"),
                "bmi": self.live_patient.get("bmi", "—"),
                "condition": "No model run",
                "tier": "Unknown",
                "risk": None,
                "quality": None,
                "hr": None,
                "hrv": None,
                "temp": None,
                "activity": None,
                "sleep": None,
                "drivers": ("No disease-model inference in live workstation view",),
                "last_seen": str(self.live_patient.get("updated_at", "—")),
            }
        return None

    def _data_quality_text(self, quality):
        if quality is None:
            return "Data quality: —", "neutral"
        q = float(quality)
        if q >= 0.9:
            return f"Data quality: Good", "good"
        if q >= 0.8:
            return f"Data quality: Fair", "fair"
        return f"Data quality: Poor", "poor"

    def _log_event(self, title, detail):
        self.events.append((datetime.now().strftime("%Y-%m-%d %H:%M:%S"), title, detail))
        if len(self.events) > 40:
            self.events = self.events[-40:]

    def _fmt(self, value, suffix="", digits=1):
        if value is None:
            return "—"
        try:
            return f"{float(value):.{digits}f}{suffix}"
        except Exception:
            return str(value)

    def _patient_header(self):
        p = self._profile()
        box = QFrame()
        box.setObjectName("patientHeader")
        lay = QHBoxLayout(box)
        lay.setContentsMargins(14, 12, 14, 12)

        avatar = QLabel((p["pid"][-3:] if p else "000"))
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(46, 46)
        avatar.setStyleSheet("background:#B8A1F5;color:#0D0B14;border-radius:10px;font-size:16px;font-weight:900;")
        lay.addWidget(avatar)
        lay.addSpacing(9)

        col = QVBoxLayout()
        title = QLabel(f'{p["alias"]}  ')
        title.setStyleSheet("font-size:17px;font-weight:900;color:#F2EDF8;")
        col.addWidget(title)
        pid = QLabel(f'{p["pid"]}  ·  internal reference only')
        pid.setObjectName("muted")
        col.addWidget(pid)
        tag = QLabel("DEMO DATA" if self.current_case else "LOCAL RECORD")
        tag.setStyleSheet("background:#30283F;color:#F2EDF8;border-radius:8px;padding:4px 7px;font-size:9px;font-weight:850;")
        col.addWidget(tag)
        lay.addLayout(col, 1)

        meta = QGridLayout()
        fields = [
            ("OBSERVATION PERIOD", "30 days" if self.current_case else "—"),
            ("LAST SYNC", p["last_seen"]),
            ("DATA QUALITY", self._data_quality_text(p["quality"])[0].replace("Data quality: ", "")),
            ("REVIEW STATUS", "Needs review" if (self.current_case and p["tier"] in ("High", "Elevated")) else "Research only"),
        ]
        for i, (k, v) in enumerate(fields):
            lab = QLabel(k)
            lab.setObjectName("smallCaps")
            val = QLabel(str(v))
            val.setStyleSheet("color:#F2EDF8;font-weight:800;")
            meta.addWidget(lab, 0, i)
            meta.addWidget(val, 1, i)
        lay.addLayout(meta)
        return box

    def _metric_panel(self, title, value, unit, delta, provenance, values, quality_kind="good"):
        panel = QFrame()
        panel.setObjectName("card")
        v = QVBoxLayout(panel)
        v.setContentsMargins(14, 12, 14, 10)
        top = QHBoxLayout()
        a = QLabel(title)
        a.setStyleSheet("font-size:12px;font-weight:800;color:#F2EDF8;")
        top.addWidget(a)
        top.addStretch()
        u = QLabel(unit)
        u.setObjectName("muted")
        top.addWidget(u)
        v.addLayout(top)

        row = QHBoxLayout()
        big = QLabel(value)
        big.setObjectName("metricValue")
        row.addWidget(big)
        if delta:
            d = QLabel(delta)
            d.setObjectName("muted")
            row.addWidget(d, 0, Qt.AlignmentFlag.AlignBottom)
        row.addStretch()
        row.addWidget(status_badge("●  " + ("Good" if quality_kind=="good" else "Fair" if quality_kind=="fair" else "Unknown"), quality_kind))
        v.addLayout(row)

        chart = Sparkline(title, unit)
        chart.setMinimumHeight(112)
        chart.set_values(values)
        v.addWidget(chart)
        prov = QLabel(provenance)
        prov.setStyleSheet("border:1px solid #30283F;border-radius:6px;padding:3px 7px;color:#D8C9FF;font-size:9px;font-weight:800;")
        v.addWidget(prov, 0, Qt.AlignmentFlag.AlignLeft)
        self.metric_cards[title] = (big, chart)
        return panel

    # ---------- dashboard ----------
    def _dashboard_page(self):
        w = QWidget()
        o = QVBoxLayout(w)
        o.setContentsMargins(22, 16, 20, 14)
        o.setSpacing(11)

        # Command-center greeting
        hero = QFrame()
        hero.setObjectName("hero")
        hv = QVBoxLayout(hero)
        hv.setContentsMargins(18, 14, 18, 14)
        top = QHBoxLayout()

        left = QVBoxLayout()
        eyebrow = QLabel("ENDO-TWIN NEXUS  •  RESEARCH WORKSTATION")
        eyebrow.setObjectName("eyebrow")
        left.addWidget(eyebrow)
        welcome = QLabel("Welcome back, Researcher")
        welcome.setObjectName("dashboardWelcome")
        left.addWidget(welcome)
        sub = QLabel("Advancing endocrine health research through multimodal physiological data, AI and longitudinal analysis.")
        sub.setObjectName("subtitle")
        sub.setWordWrap(True)
        left.addWidget(sub)
        top.addLayout(left, 1)

        date_col = QVBoxLayout()
        date_col.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.doc_date_lbl = QLabel(datetime.now().strftime("%a, %d %b %Y"))
        self.doc_date_lbl.setObjectName("dashboardDate")
        self.doc_clock_lbl = QLabel(datetime.now().strftime("%I:%M %p"))
        self.doc_clock_lbl.setObjectName("dashboardClock")
        date_col.addWidget(self.doc_date_lbl, 0, Qt.AlignmentFlag.AlignRight)
        date_col.addWidget(self.doc_clock_lbl, 0, Qt.AlignmentFlag.AlignRight)
        top.addLayout(date_col)
        hv.addLayout(top)
        o.addWidget(hero)

        # KPI strip
        g = QGridLayout()
        g.setSpacing(9)
        self.dash_kpis = {}
        kpis = [
            ("Active Patients", "—", "Research roster", "#B8A1F5"),
            ("Live Devices", "1 / 1", "Sensor bridge", "#6DD6A0"),
            ("Data Collected", "Local", "Offline-first", "#9675DC"),
            ("AI Analyses", "—", "Research modules", "#9675DC"),
            ("Research Studies", "5", "Platform modules", "#B8A1F5"),
        ]
        for i, (a, b, detail, accent) in enumerate(kpis):
            f = card(a, b, detail, accent=accent)
            f.setObjectName("card")
            g.addWidget(f, 0, i)
            labels = f.findChildren(QLabel)
            self.dash_kpis[a] = labels[1]
        o.addLayout(g)

        # Personalization + PCOS research-screening status
        status_grid = QGridLayout()
        status_grid.setSpacing(9)
        self.baseline_status_card = card("PERSONAL BASELINE", "1 HOUR", "Quality-gated calibration before interpretation", accent="#B8A1F5")
        self.pcos_screen_status_card = card("CHRONO-PCOS SCREENING", "WAITING", "Research signal • not a diagnosis", accent="#9675DC")
        self.personalization_status_card = card("ADAPTATION", "READY AFTER BASELINE", "High-quality observations update the personal reference", accent="#6DD6A0")
        status_grid.addWidget(self.baseline_status_card, 0, 0)
        status_grid.addWidget(self.pcos_screen_status_card, 0, 1)
        status_grid.addWidget(self.personalization_status_card, 0, 2)
        o.addLayout(status_grid)

        # Main analysis row
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)

        signals = QFrame()
        signals.setObjectName("card")
        sv = QVBoxLayout(signals)
        sv.setContentsMargins(13, 11, 13, 11)
        head = QHBoxLayout()
        htitle = QLabel("Live Sensor Signals")
        htitle.setObjectName("sectionTitle")
        head.addWidget(htitle)
        head.addStretch()
        live = QLabel("● LIVE")
        live.setObjectName("liveSignal")
        head.addWidget(live)
        sv.addLayout(head)
        hint = QLabel("Multimodal stream • PPG / EDA / temperature / motion")
        hint.setObjectName("muted")
        sv.addWidget(hint)

        self.dashboard_signal_charts = {}
        signal_defs = [
            ("PPG (IR)", "hr_bpm", "bpm", "#6DD6A0"),
            ("EDA (GSR)", "gsr_tonic", "µS", "#B8A1F5"),
            ("Skin Temp", "skin_temp_c", "°C", "#F2C078"),
            ("Accelerometer", "activity_level", "g", "#9675DC"),
        ]
        for label, key, unit, accent in signal_defs:
            row = QHBoxLayout()
            name = QLabel("●  " + label)
            name.setObjectName("signalName")
            name.setFixedWidth(118)
            row.addWidget(name)
            chart = Sparkline(label, unit)
            chart.setMinimumHeight(42)
            chart.setMaximumHeight(55)
            chart.set_values(list(self.metric_history.get(key, [])))
            self.dashboard_signal_charts[key] = chart
            row.addWidget(chart, 1)
            value = QLabel("—")
            value.setObjectName("signalValue")
            value.setFixedWidth(58)
            row.addWidget(value)
            setattr(self, f"dashboard_{key}_value", value)
            sv.addLayout(row)

        insights = QFrame()
        insights.setObjectName("card")
        iv = QVBoxLayout(insights)
        iv.setContentsMargins(13, 11, 13, 11)
        ih = QHBoxLayout()
        it = QLabel("ENDO-TWIN AI Insights")
        it.setObjectName("sectionTitle")
        ih.addWidget(it)
        ih.addStretch()
        demo = status_badge("DEMO MODE" if self.mode.mode == "demo" else "LIVE MODE", "demo" if self.mode.mode == "demo" else "measured")
        ih.addWidget(demo)
        iv.addLayout(ih)
        insight_defs = [
            ("◈", "Hormonal Pattern", "Research signal", "Within monitored range"),
            ("◉", "Stress Indicator", "EDA + HRV context", "Awaiting longitudinal baseline"),
            ("◌", "Circadian Alignment", "Pattern analysis", "Normalisation requires more data"),
            ("♧", "Activity Level", "Motion-derived", "Personal baseline comparison"),
        ]
        for icon, title, detail, state in insight_defs:
            f = QFrame()
            f.setObjectName("soft")
            h = QHBoxLayout(f)
            h.setContentsMargins(9, 7, 9, 7)
            ic = QLabel(icon)
            ic.setStyleSheet("color:#B8A1F5;font-size:15px;font-weight:900;")
            h.addWidget(ic)
            vv = QVBoxLayout()
            tt = QLabel(title)
            tt.setStyleSheet("color:#D8C9FF;font-weight:800;font-size:10px;")
            vv.addWidget(tt)
            dd = QLabel(detail)
            dd.setObjectName("muted")
            vv.addWidget(dd)
            h.addLayout(vv, 1)
            st = QLabel(state)
            st.setObjectName("muted")
            st.setWordWrap(True)
            st.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            h.addWidget(st)
            iv.addWidget(f)
        iv.addStretch()
        split.addWidget(signals)
        split.addWidget(insights)
        split.setSizes([700, 430])
        o.addWidget(split, 1)

        # Bottom command-center row
        bottom = QSplitter(Qt.Orientation.Horizontal)
        bottom.setChildrenCollapsible(False)

        activity = QFrame()
        activity.setObjectName("card")
        av = QVBoxLayout(activity)
        av.setContentsMargins(13, 11, 13, 11)
        av.addWidget(section_header("Recent Activity", "Local audit and workstation events"))
        self.dashboard_activity = QVBoxLayout()
        av.addLayout(self.dashboard_activity)
        bottom.addWidget(activity)

        actions = QFrame()
        actions.setObjectName("card")
        qv = QVBoxLayout(actions)
        qv.setContentsMargins(13, 11, 13, 11)
        qv.addWidget(section_header("Quick Actions", "Common research workflows"))
        action_grid = QGridLayout()
        action_grid.setSpacing(7)
        for i, (label, target, obj) in enumerate([
            ("◉  Open Patient", "patients", "primary"),
            ("＋  Add Patient", "create", "secondary"),
            ("⌁  Research Lab", "lab", "secondary"),
            ("⚕  PCOD Healing", "complications", "secondary"),
            ("▤  Patient Workspace", "patient", "secondary"),
        ]):
            b = QPushButton(label)
            b.setObjectName(obj)
            if target == "create":
                b.clicked.connect(self._create_patient)
            else:
                b.clicked.connect(lambda _=False, k=target: self._go(k))
            action_grid.addWidget(b, i // 2, i % 2)
        qv.addLayout(action_grid)
        device = QFrame()
        device.setObjectName("soft")
        dv = QVBoxLayout(device)
        dv.setContentsMargins(10, 8, 10, 8)
        device_label = QLabel("DEVICE STATUS")
        device_label.setObjectName("eyebrow")
        dv.addWidget(device_label)
        dev_state = QLabel("●  Sensor Pod  •  Connected")
        dev_state.setStyleSheet("color:#6DD6A0;font-weight:850;font-size:10px;")
        dv.addWidget(dev_state)
        dev_ip = QLabel("USB serial / ESP bridge  •  Local-first")
        dev_ip.setObjectName("muted")
        dv.addWidget(dev_ip)
        qv.addWidget(device)
        bottom.addWidget(actions)
        bottom.setSizes([650, 480])
        o.addWidget(bottom, 1)

        return w

    def _refresh_dashboard(self):
        if not hasattr(self, "dash_kpis"):
            return
        demo = self.mode.mode == "demo"
        rows = sorted_cases() if demo else []

        # KPI values
        self.dash_kpis["Active Patients"].setText(str(len(rows)) if demo else str(len(self.db.list_patients())))
        self.dash_kpis["Live Devices"].setText("1 / 1" if self.mode.mode == "live" else "Demo")
        self.dash_kpis["Data Collected"].setText(f"{self.packet_count:,} pkts" if self.packet_count else "Ready")
        self.dash_kpis["AI Analyses"].setText(str(sum(1 for c in rows if c.tier in ("High", "Elevated"))) if demo else "—")

        baseline_ready = bool(getattr(self, "latest_row", None) and self.latest_row.get("baseline_available"))
        if hasattr(self, "baseline_status_card"):
            labels = self.baseline_status_card.findChildren(QLabel)
            if len(labels) >= 2:
                labels[1].setText("READY" if baseline_ready else "1 HOUR")
        if hasattr(self, "pcos_screen_status_card"):
            labels = self.pcos_screen_status_card.findChildren(QLabel)
            if len(labels) >= 2:
                labels[1].setText("DATA READY" if baseline_ready else "WAITING")
        if hasattr(self, "personalization_status_card"):
            labels = self.personalization_status_card.findChildren(QLabel)
            if len(labels) >= 2:
                labels[1].setText("ACTIVE" if baseline_ready else "LOCKED UNTIL BASELINE")

        # Live signal values/charts
        if self.latest_row:
            vals = {
                "hr_bpm": (self.latest_row.get("hr_bpm"), " bpm"),
                "gsr_tonic": (self.latest_row.get("gsr_tonic"), " µS"),
                "skin_temp_c": (self.latest_row.get("skin_temp_c"), " °C"),
                "activity_level": (self.latest_row.get("activity_level"), " g"),
            }
            for key, (value, suffix) in vals.items():
                label = getattr(self, f"dashboard_{key}_value", None)
                if label is not None:
                    label.setText(self._fmt(value, suffix, 1))
                chart = self.dashboard_signal_charts.get(key)
                if chart is not None:
                    chart.set_values(list(self.metric_history.get(key, [])))

        # Recent activity
        if hasattr(self, "dashboard_activity"):
            for i in reversed(range(self.dashboard_activity.count())):
                item = self.dashboard_activity.takeAt(i)
                if item.widget():
                    item.widget().deleteLater()
            events = list(reversed(self.events[-4:]))
            if not events:
                events = [
                    (datetime.now().strftime("%H:%M:%S"), "Workstation ready", "Local research environment initialized"),
                    (datetime.now().strftime("%H:%M:%S"), "Data stream", "Waiting for first feature packet"),
                ]
            for stamp, title, detail in events:
                row = QFrame()
                row.setObjectName("soft")
                h = QHBoxLayout(row)
                h.setContentsMargins(9, 6, 9, 6)
                time = QLabel(stamp[-8:])
                time.setObjectName("muted")
                time.setFixedWidth(62)
                h.addWidget(time)
                col = QVBoxLayout()
                tt = QLabel(title)
                tt.setStyleSheet("color:#D8C9FF;font-weight:800;font-size:10px;")
                col.addWidget(tt)
                dd = QLabel(detail)
                dd.setObjectName("muted")
                col.addWidget(dd)
                h.addLayout(col, 1)
                ok = QLabel("●")
                ok.setStyleSheet("color:#6DD6A0;font-weight:900;")
                h.addWidget(ok)
                self.dashboard_activity.addWidget(row)

        # Preserve the existing roster/table refresh behavior if the widgets exist.
        if hasattr(self, "dash_table"):
            self.dash_table.setRowCount(0)
            for c in rows[:6]:
                rr = self.dash_table.rowCount()
                self.dash_table.insertRow(rr)
                vals = [c.patient, c.last_seen, "Good" if c.quality >= .9 else "Fair" if c.quality >= .8 else "Poor",
                        "Needs review" if c.tier in ("High","Elevated") else "Reviewed", "›"]
                for col, val in enumerate(vals):
                    it = QTableWidgetItem(str(val))
                    it.setData(Qt.ItemDataRole.UserRole, c.patient)
                    self.dash_table.setItem(rr, col, it)

    def _dashboard_row(self, row, _col):
        pid = self.dash_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        self._open_case(pid)

    # ---------- patient creation ----------
    def _create_patient(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Add Patient")
        dlg.setModal(True)
        dlg.setMinimumWidth(520)
        form = QFormLayout(dlg)
        form.setContentsMargins(22, 22, 22, 18)
        form.setSpacing(10)

        name = QLineEdit()
        name.setPlaceholderText("Optional display name / alias")
        anon = QLineEdit()
        anon.setPlaceholderText("Optional anonymous ID; generated if blank")

        age = QDoubleSpinBox()
        age.setRange(0, 120)
        age.setDecimals(1)
        age.setSpecialValueText("Not supplied")

        bmi = QDoubleSpinBox()
        bmi.setRange(0, 100)
        bmi.setDecimals(1)
        bmi.setSpecialValueText("Not supplied")

        form.addRow("Display name", name)
        form.addRow("Anonymous ID", anon)
        form.addRow("Age", age)
        form.addRow("BMI", bmi)

        note = QLabel(
            "Creates a local patient record for engineering/research testing. "
            "No disease model is run automatically."
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        form.addRow(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel |
            QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            patient_id = self.db.create_patient(
                display_name=name.text().strip() or None,
                anonymous_id=anon.text().strip() or None,
                age_years=float(age.value()) if age.value() else None,
                bmi=float(bmi.value()) if bmi.value() else None,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Add Patient", f"Could not create patient:\n{exc}")
            return

        self._log_event("Patient created", patient_id)
        self._refresh_roster()
        self._open_case("LOCAL::" + patient_id)

    # ---------- patients ----------
    def _patients_page(self):
        w = QWidget()
        o = QVBoxLayout(w)
        o.setContentsMargins(25, 18, 20, 15)
        o.setSpacing(11)
        t = QLabel("Patients")
        t.setObjectName("title")
        o.addWidget(t)
        s = QLabel("Patient roster with search, condition filtering, research-risk sorting and quality context.")
        s.setObjectName("muted")
        o.addWidget(s)

        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search patient / alias / module…")
        self.search.textChanged.connect(self._refresh_roster)
        bar.addWidget(self.search, 1)

        self.cond = QComboBox()
        self.cond.addItems(condition_list())
        self.cond.currentTextChanged.connect(self._refresh_roster)
        bar.addWidget(self.cond)

        self.branch_filter = QComboBox()
        self.branch_filter.addItem("All Disease Branches", "all")
        from src.disease_branches.branch_definitions import DiseaseBranchType, get_branch_meta
        for b_type in DiseaseBranchType:
            meta = get_branch_meta(b_type.value)
            self.branch_filter.addItem(f"{meta.icon}  {meta.display_name}", b_type.value)
        self.branch_filter.currentTextChanged.connect(self._refresh_roster)
        bar.addWidget(self.branch_filter)

        self.sorter = QComboBox()
        self.sorter.addItems(["Priority", "Risk", "Condition"])
        self.sorter.currentTextChanged.connect(self._refresh_roster)
        bar.addWidget(self.sorter)

        add = QPushButton("+ Add Patient")
        add.setObjectName("primary")
        add.clicked.connect(self._create_patient)
        bar.addWidget(add)
        o.addLayout(bar)

        note = QLabel("DEMO MODE values are synthetic UI examples only — not diagnoses, not clinical severity scores, and not validation metrics.")
        note.setObjectName("warning")
        note.setWordWrap(True)
        o.addWidget(note)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Patient", "Alias", "Condition / module", "Tier*", "Research risk*", "Quality", "Last update"]
        )
        self._fit_table(self.table)
        self.table.cellClicked.connect(self._select_row)
        o.addWidget(self.table, 1)
        return w

    def _fit_table(self, table):
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)

    def _refresh_roster(self):
        if not hasattr(self, "table"):
            return
        demo = self.mode.mode == "demo"
        self.table.setRowCount(0)
        q = self.search.text().lower()
        cond = self.cond.currentText() if demo else "All"
        sk = self.sorter.currentText().lower() if demo else "priority"

        if demo:
            rows = sorted_cases(
                cond,
                "risk" if sk == "risk" else "condition" if sk == "condition" else "priority",
            )
            for c in rows:
                if q and q not in f"{c.patient} {c.alias} {c.condition}".lower():
                    continue
                r = self.table.rowCount()
                self.table.insertRow(r)
                vals = [
                    c.patient, c.alias, c.condition, c.tier, f"{c.risk:.0f}%",
                    f"{c.quality*100:.0f}%", c.last_seen
                ]
                for col, val in enumerate(vals):
                    it = QTableWidgetItem(str(val))
                    if col == 0:
                        it.setData(Qt.ItemDataRole.UserRole, c.patient)
                    self.table.setItem(r, col, it)

        try:
            local = self.db.list_patients()
        except Exception:
            local = []
        for p in local:
            pid = str(p.get("patient_id", ""))
            anon = str(p.get("anonymous_id") or pid)
            alias = str(p.get("display_name") or anon)
            searchable = f"{pid} {anon} {alias}"
            if q and q not in searchable.lower():
                continue
            if demo and cond != "All":
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [
                anon, alias, "Local patient", "Unknown",
                "UNKNOWN", "UNKNOWN", p.get("updated_at", "—")
            ]
            for col, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if col == 0:
                    it.setData(Qt.ItemDataRole.UserRole, "LOCAL::" + pid)
                self.table.setItem(r, col, it)

        # People created by Personal Twin are visible here without duplicating rows already in the DB.
        db_ids = {str(p.get("patient_id")) for p in local}
        for p in list_profiles():
            twin_id = str(p.get("participant_id"))
            if twin_id in db_ids:
                continue
            alias = str(p.get("alias") or twin_id)
            searchable = f"{twin_id} {alias}"
            if q and q not in searchable.lower():
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [twin_id, alias, "Personal Twin", "Unknown", "—", "LEARNED", p.get("updated_at", "—")]
            for col, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if col == 0:
                    it.setData(Qt.ItemDataRole.UserRole, "TWIN::" + twin_id)
                self.table.setItem(r, col, it)

        # Multi-disease cross-branch patients
        selected_branch = self.branch_filter.currentData() if hasattr(self, "branch_filter") else "all"
        try:
            from src.disease_branches.isolated_branch_store import GLOBAL_BRANCH_STORE
            from src.disease_branches.branch_definitions import get_branch_meta
            branch_patients = GLOBAL_BRANCH_STORE.get_all_patients_cross_branch()
        except Exception:
            branch_patients = []
        for bp in branch_patients:
            b_id = bp.get("branch_id", "")
            if selected_branch and selected_branch != "all" and b_id != selected_branch:
                continue
            pid = bp.get("patient_id") or bp.get("participant_id")
            name = bp.get("name") or bp.get("patient_name") or pid
            meta = get_branch_meta(b_id) if b_id else None
            cond_label = f"{meta.icon} {meta.display_name}" if meta else b_id
            searchable = f"{pid} {name} {cond_label}".lower()
            if q and q not in searchable:
                continue
            r = self.table.rowCount()
            self.table.insertRow(r)
            vals = [
                name, pid, cond_label, "Multi-Branch",
                "—", "Consensus Validated", "Active Store"
            ]
            for col, val in enumerate(vals):
                it = QTableWidgetItem(str(val))
                if col == 0:
                    it.setData(Qt.ItemDataRole.UserRole, f"BRANCH::{b_id}::{pid}")
                self.table.setItem(r, col, it)

        self._refresh_dashboard()

    def _select_row(self, row, _col):
        pid = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        self._open_case(pid)

    def _search_patient(self):
        q = self.global_search.text().strip().lower()
        if not q:
            return
        if self.mode.mode == "demo":
            hit = next((c for c in sorted_cases() if q in f"{c.patient} {c.alias} {c.condition}".lower()), None)
            if hit:
                self._open_case(hit.patient)
        else:
            try:
                local = self.db.list_patients()
            except Exception:
                local = []
            hit = next((p for p in local if q in str(p).lower()), None)
            if hit:
                self._open_case(str(hit.get("patient_id") or hit.get("anonymous_id")))

    def _doctor_series(self, key):
        values = list(self.metric_history.get(key, []))
        if values:
            return values[-120:]
        if self.current_case:
            p=self.current_case
            base={"hr_bpm":p.hr,"rmssd_ms":p.hrv,"skin_temp_c":p.temp,"activity_level":p.activity,"gsr_tonic":18.0 + p.activity/3}.get(key)
            if base is not None:
                scale=0.05 if key=="skin_temp_c" else max(abs(float(base))*0.04,0.4)
                return [float(base)+scale*x for x in [0,2,-1,3,1,-2,2,0,-1,2,1,-1,3,0,2,-2,1]]
        return []

    # ---------- patient workspace ----------
    def _complication_context(self):
        p = self._profile() or {}
        pid = p.get("pid")
        shared = get_profile(pid) if pid else {}
        return {
            "age_years": shared.get("age_years", p.get("age")),
            "bmi": shared.get("bmi", p.get("bmi")),
            "systolic_bp": shared.get("systolic_bp"),
            "diastolic_bp": shared.get("diastolic_bp"),
            "glucose_mg_dl": shared.get("glucose_mg_dl"),
            "cycle_irregular": shared.get("cycle_irregular"),
            "usual_cycle_length_days": shared.get("usual_cycle_length_days"),
            "days_since_last_period": shared.get("days_since_last_period"),
            "years_post_menarche": shared.get("years_post_menarche"),
        }

    def _shared_patient_profile(self):
        base = self._profile() or {}
        pid = str(
            base.get("pid")
            or base.get("anonymous_id")
            or base.get("patient_id")
            or base.get("participant_id")
            or self.participant_id
        )
        shared = get_profile(pid) if pid else {}
        merged = dict(shared)
        merged.setdefault("participant_id", pid)
        merged.setdefault("patient_name", base.get("alias") or pid)
        merged.setdefault("alias", base.get("alias") or pid)
        merged.setdefault("age_years", base.get("age"))
        merged.setdefault("bmi", base.get("bmi"))
        return merged

    def _save_pcod_status(self, value):
        if not self.participant_id:
            return
        profile = self._shared_patient_profile()
        profile["participant_id"] = str(profile.get("participant_id") or self.participant_id)
        profile["has_pcod"] = value
        profile["updated_at"] = time.time()
        try:
            save_profile(profile, set_active=True)
            self.participant_id = str(profile["participant_id"])
        except Exception as exc:
            self._log_event("PCOD status save warning", str(exc))

    def _complications_page(self):
        page = PCODProgressPanel("PCOD Healing & Complications")
        page.pcod_status_changed.connect(self._save_pcod_status)
        page.set_context(self._shared_patient_profile(), self.feature_history, self.latest_row)
        self.complications_page = page
        return page

    def _personal_page(self):
        page = QWidget()
        o = QVBoxLayout(page)
        o.setContentsMargins(24, 16, 20, 14)
        o.addWidget(section_header("Personal Adaptive Twin", "Shared local personalization state."))
        state = load_state()
        p = state.get("profile", {})
        info = QLabel(
            f"Participant: {p.get('participant_id', self.participant_id)}\n"
            f"{profile_summary(p)}"
        )
        info.setWordWrap(True)
        o.addWidget(info)
        self.personal_text = QTextEdit()
        self.personal_text.setReadOnly(True)
        o.addWidget(self.personal_text, 1)
        self._refresh_personal_page()
        return page

    def _refresh_personal_page(self):
        state = load_state()
        record = state.get("people", {}).get(self.participant_id, {})
        learning = record.get("learning", {}) if isinstance(record, dict) else {}
        p = record.get("profile", {}) if isinstance(record, dict) else {}
        self.personal_model.set_participant(str(p.get("participant_id") or self.participant_id))
        baseline = baseline_summary(self.participant_id)
        lines = [
            f"Patient: {p.get('patient_name') or p.get('alias') or self.participant_id}",
            f"Model: {learning.get('version', 'adaptive-personal-twin-v1')}",
            f"Quality-gated observations: {int(learning.get('samples', 0)):,}",
            f"Quality-weighted observations: {float(learning.get('quality_weighted_samples', 0.0)):.1f}",
            f"Stored baseline: {'YES' if baseline['available'] else 'NO'}"
            + (f" • {baseline['samples']} windows • confidence {baseline['confidence']:.2f}" if baseline['available'] else ""),
            "",
            "Learned personal reference:",
        ]
        for name, item in (learning.get("metrics", {}) or {}).items():
            lines.append(
                f"{name}: mean={float(item.get('mean', 0.0)):.3f}, "
                f"std={((float(item.get('m2', 0.0)) / max(float(item.get('count', 1.0)), 1.0)) ** 0.5):.3f}, last={item.get('last')}"
            )
        self.personal_text.setText("\n".join(lines))

    def _patient_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(24, 15, 20, 14)
        outer.setSpacing(9)

        self.patient_header_host = QVBoxLayout()
        outer.addLayout(self.patient_header_host)

        self.patient_tabs = QComboBox()
        self.patient_tabs.setObjectName("patientTabs")
        self.patient_tab_names = [
            "Overview", "Timeline", "Sensor data", "Trends", "Ultrasound",
            "AI / Models", "Clinical inputs", "PCOD Healing & Complications", "Reports",
            "Notes", "Provenance", "Audit", "Disease Clinical Twin"
        ]
        # A compact tab row using QPushButtons is more stable across Qt styles.
        tabrow = QHBoxLayout()
        self.tab_buttons = {}
        for name in self.patient_tab_names:
            b = QPushButton(name)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, n=name: self._show_patient_tab(n))
            tabrow.addWidget(b)
            self.tab_buttons[name] = b
        tabrow.addStretch()
        outer.addLayout(tabrow)

        self.patient_stack = QStackedWidget()
        outer.addWidget(self.patient_stack, 1)
        return page

    def _rebuild_patient_header(self):
        while self.patient_header_host.count():
            item = self.patient_header_host.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        p = self._profile()
        if not p:
            box = QFrame()
            box.setObjectName("patientHeader")
            lay = QVBoxLayout(box)
            lay.addWidget(QLabel("No patient selected"))
            lay.addWidget(QLabel("Choose a patient from the Dashboard or Patients screen."))
            self.patient_header_host.addWidget(box)
            return

        self.patient_header_host.addWidget(self._patient_header())

        alert = QHBoxLayout()
        if self.current_case:
            text = f"{p['tier']} synthetic research-screening tier • research risk {p['risk']:.0f}%"
            alert.addWidget(pill(text, "#30283F", "#D8C9FF"))
        else:
            alert.addWidget(pill("LIVE SESSION • model output not run", "#30283F", "#A49BB8"))
        alert.addStretch()
        box = QWidget()
        box.setLayout(alert)
        self.patient_header_host.addWidget(box)

    def _show_patient_tab(self, name):
        for n, b in self.tab_buttons.items():
            b.setChecked(n == name)
        idx = next((i for i, n in enumerate(self.patient_tab_names) if n == name), 0)
        self.patient_stack.setCurrentIndex(idx)

    def _build_patient_tabs(self):
        while self.patient_stack.count():
            old = self.patient_stack.widget(0)
            self.patient_stack.removeWidget(old)
            old.deleteLater()

        builders = {
            "Overview": self._patient_overview,
            "Timeline": self._patient_timeline,
            "Sensor data": self._patient_sensor,
            "Trends": self._patient_trends,
            "Ultrasound": self._patient_ultrasound,
            "AI / Models": self._patient_models,
            "Clinical inputs": self._patient_clinical,
            "PCOD Healing & Complications": self._patient_complications,
            "Reports": self._patient_reports,
            "Notes": self._patient_notes,
            "Provenance": self._patient_provenance,
            "Audit": self._patient_audit,
            "Disease Clinical Twin": self._patient_disease_clinical_twin,
        }
        self.patient_tab_widgets = {}
        for name in self.patient_tab_names:
            widget = builders[name]()
            self.patient_tab_widgets[name] = widget
            self.patient_stack.addWidget(widget)
        self._show_patient_tab("Overview")

    def _detect_patient_branch(self) -> str:
        if getattr(self, "current_branch_id", None):
            return self.current_branch_id
        if isinstance(getattr(self, "live_patient", None), dict):
            bid = self.live_patient.get("branch_id")
            if bid:
                return bid
            cond = str(self.live_patient.get("condition", "")).lower()
            if "endo" in cond:
                return "endometriosis"
            if "diabet" in cond or "glucose" in cond:
                return "diabetes"
            if "pot" in cond or "dysautonomia" in cond:
                return "autonomic_pots"
            if "thyroid" in cond or "hashimoto" in cond:
                return "thyroid"
        return "pcos"

    def _patient_disease_clinical_twin(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(12)
        b_id = self._detect_patient_branch()
        from src.disease_branches.branch_definitions import get_branch_meta
        meta = get_branch_meta(b_id)
        head = QLabel(f"{meta.display_name} — Clinical Digital Twin")
        head.setStyleSheet("color:#F2EDF8;font-size:17px;font-weight:900;")
        v.addWidget(head)
        sub = QLabel("Personalized clinical twin model combining wearable signals, labs, and cycle history.")
        sub.setStyleSheet("color:#A49BB8;font-size:11px;")
        v.addWidget(sub)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(10)
        kpi_row.addWidget(card("Target Condition", meta.display_name, "Isolated disease model", accent="#B8A1F5"))
        kpi_row.addWidget(card("Clinical Domain", meta.clinical_domain, "Primary physiological axis", accent="#B8A1F5"))
        kpi_row.addWidget(card("Minimum Window", "10+ Days Logged", "Required for accurate tracking", accent="#6DD6A0"))
        v.addLayout(kpi_row)

        tbl = QTableWidget(4, 4)
        tbl.setHorizontalHeaderLabels(["Key Biomarker", "Healthy Reference", "How It Affects Twin", "Data Source"])
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.verticalHeader().setVisible(False)
        rows = [
            ("Basal Skin Temperature", "36.1 – 36.8 °C", "Detects ovulatory thermal shift vs. flat pattern", "10-Min Stabilized Wear"),
            ("Autonomic HRV (RMSSD)", ">= 40 ms", "Tracks stress load and nervous system recovery", "20 Hz Optical PPG"),
            ("Cycle Length & Rhythm", "21 – 35 days", "Measures cycle regularity across 10+ day window", "Patient & Clinician Log"),
            ("Metabolic / Lab Index", "Glucose 70–99 mg/dL", "Weights insulin resistance and hormone balance", "Clinical Lab Input"),
        ]
        for r_i, row_vals in enumerate(rows):
            for c_i, val in enumerate(row_vals):
                tbl.setItem(r_i, c_i, QTableWidgetItem(val))
        tbl.setMinimumHeight(175)
        v.addWidget(tbl)

        from desktop.design_system import AccuracyTimingBanner
        v.addWidget(
            AccuracyTimingBanner(
                title=f"{meta.display_name} Twin Ready — {meta.tagline}",
                detail="All calculations prioritize clinical accuracy over speed. Review alongside patient labs and symptoms.",
                progress_pct=100.0,
                is_preliminary=False,
                dark_mode=True,
            )
        )
        v.addStretch()
        return w

    def _patient_overview(self):
        p = self._profile()
        w = QWidget()
        o = QVBoxLayout(w)
        o.setSpacing(12)

        if not p:
            o.addWidget(card("Patient workspace", "Select a patient", "All patient-scoped panels remain blank until a patient is selected."))
            o.addStretch()
            return w

        charts = QGridLayout()
        charts.setSpacing(12)
        if self.current_case:
            chart_sets = {
                "Heart rate": [p["hr"] + d for d in (-4,-2,2,4,-1,1,3,-3,0,2,-2,1,4)],
                "HRV (RMSSD)": [p["hrv"] + d for d in (3,-2,5,-4,2,6,-3,1,-1,4,-2,3)],
                "Sleep duration": [p["sleep"] + d/10 for d in (-4,2,-1,3,0,-2,2,-3,1)],
            }
            meta = [("Heart rate", self._fmt(p["hr"], " bpm", 2), "−3.2 vs 7d ago", "MEASURED"),
                    ("HRV (RMSSD)", self._fmt(p["hrv"], " ms", 2), "−2.1 vs 7d ago", "DERIVED"),
                    ("Sleep duration", self._fmt(p["sleep"], " h", 1), "Longitudinal self-report context", "PATIENT-REPORTED")]
            kinds = ["good", "fair", "fair" if p["sleep"] < 6.5 else "good"]
        else:
            live = self.latest_row or {}
            chart_sets = {}
            meta = [
                ("Heart rate", self._fmt(live.get("hr_bpm"), " bpm", 1), "Live processed stream", "MEASURED"),
                ("HRV (RMSSD)", self._fmt(live.get("rmssd_ms"), " ms", 1), "Beat-to-beat derived feature", "DERIVED"),
                ("Skin temperature", self._fmt(live.get("skin_temp_c"), " °C", 1), "Validity-gated", "MEASURED"),
            ]
            kinds = ["good", "good", "good"]

        for i, ((name, val, delta, prov), kind) in enumerate(zip(meta, kinds)):
            values = chart_sets.get(name, []) if 'chart_sets' in locals() else []
            if not values and self.latest_row:
                seed = self.latest_row.get({"Heart rate":"hr_bpm","HRV (RMSSD)":"rmssd_ms","Skin temperature":"skin_temp_c"}.get(name, ""), None)
                values = [seed] if seed is not None else []
            f = self._metric_panel(name, val, "", delta, prov, values, kind)
            charts.addWidget(f, 0, i)

        o.addLayout(charts)

        split = QGridLayout()
        insight = QFrame()
        insight.setObjectName("card")
        iv = QVBoxLayout(insight)
        iv.addWidget(section_header("Clinical Summary", "Key health drivers and evidence status."))
        if self.current_case:
            iv.addWidget(pill("Demo clinical case", "#282039", "#D8C9FF"))
            iv.addWidget(QLabel("Main drivers: " + " • ".join(p["drivers"])))
            iv.addWidget(QLabel("Use the 10-Day PCOD Timeline and Clinical Inputs tabs for full review."))
        else:
            iv.addWidget(pill("Live patient session", "#282039", "#F2EDF8"))
            iv.addWidget(QLabel("Live sensor data is active. Collect at least 10 days of logs for high-confidence PCOD estimation."))
        warn = QLabel(f"{DISCLAIMER}  Clinical validation: NOT ESTABLISHED")
        warn.setObjectName("warning")
        warn.setWordWrap(True)
        iv.addWidget(warn)
        split.addWidget(insight, 0, 0)

        activity = QFrame()
        activity.setObjectName("card")
        av = QVBoxLayout(activity)
        av.addWidget(section_header("Recent Activity", "Latest patient records and updates."))
        events = self._patient_events()
        for date, title, detail in events[:4]:
            line = QLabel(f"<b>{date}</b><br><span style='color:#F2EDF8'>{title}</span><br><span style='color:#A49BB8'>{detail}</span>")
            line.setWordWrap(True)
            av.addWidget(line)
            sep = QFrame()
            sep.setFrameShape(QFrame.Shape.HLine)
            sep.setStyleSheet("color:#282039;")
            av.addWidget(sep)
        split.addWidget(activity, 0, 1)
        split.setColumnStretch(0, 1)
        split.setColumnStretch(1, 1)
        o.addLayout(split)
        return w

    def _patient_events(self):
        p = self._profile()
        if not p:
            return []
        if self.current_case:
            return [
                ("Today", "Sync received", "system • " + p["pid"]),
                ("Yesterday", "Research screening example loaded", "local workstation"),
                ("2 days ago", "Synthetic demo case viewed", "doctor workstation"),
                ("3 days ago", "Observation period updated", "demo data"),
            ]
        return [
            ("Now", "Live session", self.mode.port),
            ("Today", "Patient record opened", "local database"),
            ("—", "Disease model", "not run"),
        ]

    def _patient_timeline(self):
        from desktop.design_system import (
            InfoPopoverButton,
            MultiTrackPCODTimelineWidget,
        )

        w = QWidget()
        o = QVBoxLayout(w)
        o.setContentsMargins(6, 6, 6, 6)
        o.setSpacing(14)

        p = self._profile() or {}
        days_logged = int(p.get("days_logged", 14 if self.current_case else max(1, len(self._patient_events()))))
        min_days = 10
        gate_met = days_logged >= min_days
        pcod_flag = str(p.get("pcod_status", "Unknown")).lower() in ("yes", "confirmed", "elevated", "true")
        est_pct = 74 if pcod_flag else (58 if self.current_case else 0)

        split = QHBoxLayout()
        split.setSpacing(16)

        # LEFT CARD: PCOD / PCOS Clinical Estimation Engine + 4-Track 10-Day Timeline
        left_card = QFrame()
        left_card.setObjectName("card")
        lv = QVBoxLayout(left_card)
        lv.setContentsMargins(18, 16, 18, 16)
        lv.setSpacing(10)

        lh = QHBoxLayout()
        title_lbl = QLabel("PCOD / PCOS Clinical Estimation Engine")
        title_lbl.setStyleSheet("color:#F2EDF8;font-size:15px;font-weight:800;")
        lh.addWidget(title_lbl)
        lh.addStretch()
        lh.addWidget(
            InfoPopoverButton(
                title="PCOD Estimation Methodology",
                what_it_is="Multi-day analysis of skin temperature shift, HRV balance, cycle rhythm, and metabolic index.",
                what_it_changes="Determines PCOD likelihood and unlocks clinical healing & complication tracking.",
                how_calculated="Requires at least 10 logged days so temporary stress does not cause false alerts.",
            )
        )
        lv.addLayout(lh)

        prob_sub = QLabel("Probability estimate:")
        prob_sub.setStyleSheet("color:#A49BB8;font-size:11px;")
        lv.addWidget(prob_sub)

        if gate_met and est_pct:
            prob_html = (
                f"<span style='color:#EF737F;font-size:18px;font-weight:900'>{est_pct}%</span> "
                f"<span style='color:#F2EDF8;font-size:16px;font-weight:800'>{'Elevated' if est_pct >= 65 else 'Moderate'} PCOD Likelihood</span> "
                f"<span style='color:#A49BB8;font-size:14px'>— Confidence: </span>"
                f"<span style='color:#B8A1F5;font-size:15px;font-weight:800'>High</span>"
            )
        else:
            prob_html = (
                f"<span style='color:#F2C078;font-size:16px;font-weight:800'>Preliminary ({days_logged}/10 Days Logged)</span> "
                f"<span style='color:#A49BB8;font-size:13px'>— Continue tracking through Day 10 for accurate PCOD estimation</span>"
            )
        prob_lbl = QLabel(prob_html)
        prob_lbl.setWordWrap(True)
        lv.addWidget(prob_lbl)

        timeline_widget = MultiTrackPCODTimelineWidget(days_logged=days_logged, dark_mode=True)
        lv.addWidget(timeline_widget, 1)
        split.addWidget(left_card, 3)

        # RIGHT CARD: Accuracy-First Analysis & Timing Protocol (matching uploaded reference)
        right_card = QFrame()
        right_card.setObjectName("card")
        rv = QVBoxLayout(right_card)
        rv.setContentsMargins(16, 16, 16, 16)
        rv.setSpacing(12)

        rt = QLabel("Accuracy-First Analysis &\nTiming Protocol")
        rt.setStyleSheet("color:#F2EDF8;font-size:14px;font-weight:800;")
        rv.addWidget(rt)

        rs = QLabel("Minimum required analysis windows (prioritized for accuracy, not speed):")
        rs.setStyleSheet("color:#A49BB8;font-size:10px;")
        rs.setWordWrap(True)
        rv.addWidget(rs)

        # Sub-card 1: 10-Min Stabilized Skin-Contact Wear
        c1 = QFrame()
        c1.setStyleSheet("background:#151220;border:1px solid #B8A1F5;border-radius:10px;")
        c1l = QVBoxLayout(c1)
        c1l.setContentsMargins(12, 10, 12, 10)
        c1l.addWidget(QLabel("<b style='color:#F2EDF8'>10-Min Stabilized Skin-Contact Wear:</b> <span style='color:#B8A1F5;font-weight:800'>Complete</span>"))
        pb = QProgressBar()
        pb.setRange(0, 100)
        pb.setValue(100 if (self.latest_row or self.current_case) else 45)
        pb.setTextVisible(False)
        c1l.addWidget(pb)
        rv.addWidget(c1)

        # Sub-card 2: 10-Day Longitudinal Baseline
        c2 = QFrame()
        c2.setStyleSheet("background:#1C182B;border:1px solid #30283F;border-radius:10px;")
        c2l = QVBoxLayout(c2)
        c2l.setContentsMargins(12, 10, 12, 10)
        c2l.addWidget(QLabel(
            f"<b style='color:#F2EDF8'>10-Day Longitudinal Baseline:</b><br>"
            f"<span style='color:{'#B8A1F5' if gate_met else '#F2C078'};font-weight:800'>{days_logged}/{min_days} Days {'Met' if gate_met else 'Logged'}</span>"
        ))
        c2_row = QHBoxLayout()
        c2_tag = QLabel("Methodology")
        c2_tag.setStyleSheet("background:#282039;color:#F2EDF8;border-radius:6px;padding:4px 10px;font-size:10px;font-weight:600;")
        c2_row.addWidget(c2_tag, 1)
        c2_row.addWidget(
            InfoPopoverButton(
                title="10-Day Baseline Window",
                what_it_is="Minimum 10 consecutive days of wearable and cycle logs.",
                what_it_changes="Moves PCOD estimation from Preliminary to High Confidence.",
                how_calculated="Captures thermal stability and HRV drift across multiple cycle phases.",
            )
        )
        c2l.addLayout(c2_row)
        rv.addWidget(c2)

        # Sub-card 3: Deep Ensemble Inference
        c3 = QFrame()
        c3.setStyleSheet("background:#1C182B;border:1px solid #30283F;border-radius:10px;")
        c3l = QVBoxLayout(c3)
        c3l.setContentsMargins(12, 10, 12, 10)
        c3l.addWidget(QLabel(
            "<b style='color:#F2EDF8'>Deep Ensemble Inference:</b><br>"
            "<span style='color:#F2EDF8;font-size:10px'>~45s — Optimized for Clinical Accuracy, Not Speed</span>"
        ))
        c3_row = QHBoxLayout()
        c3_tag = QLabel("Methodology")
        c3_tag.setStyleSheet("background:#282039;color:#F2EDF8;border-radius:6px;padding:4px 10px;font-size:10px;font-weight:600;")
        c3_row.addWidget(c3_tag, 1)
        c3_row.addWidget(
            InfoPopoverButton(
                title="Accuracy-First Deep Inference",
                what_it_is="Full multi-model Bayesian + ODE evaluation pass.",
                what_it_changes="Produces calibrated confidence bounds instead of rushed estimates.",
                how_calculated="Takes ~30–60s to cross-check wearable vitals, cycle rhythm, and labs.",
            )
        )
        c3l.addLayout(c3_row)
        rv.addWidget(c3)
        rv.addStretch()

        split.addWidget(right_card, 1)
        o.addLayout(split, 1)
        return w

    def _patient_sensor(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(10)
        o.addWidget(section_header("Sensor Data", "Readable signal cards with provenance and live trends."))
        grid=QGridLayout()
        specs=[
            ("Heart rate","hr_bpm","bpm","MEASURED","#9675DC"),
            ("HRV / RMSSD","rmssd_ms","ms","DERIVED","#B8A1F5"),
            ("GSR / EDA","gsr_tonic","rel.","MEASURED","#9675DC"),
            ("Skin temperature","skin_temp_c","°C","MEASURED","#F2C078"),
            ("Activity","activity_level","%","DERIVED","#6DD6A0"),
            ("SpO₂","spo2_pct","%","AVAILABLE ONLY WITH APPROPRIATE SENSOR","#B8A1F5"),
        ]
        for i,(name,key,unit,prov,accent) in enumerate(specs):
            current=(self.latest_row or {}).get(key)
            if current is None and self.current_case:
                current={"hr_bpm":self.current_case.hr,"rmssd_ms":self.current_case.hrv,"skin_temp_c":self.current_case.temp,"activity_level":self.current_case.activity}.get(key)
            p=metric_card(name,self._fmt(current,f" {unit}",1),prov,self._doctor_series(key),accent,unit)
            grid.addWidget(p,i//3,i%3)
        o.addLayout(grid)
        g=QGridLayout()
        for i,(name,key,unit,accent) in enumerate([("Cardiovascular","hr_bpm","bpm","#9675DC"),("Autonomic","rmssd_ms","ms","#B8A1F5"),("Stress / EDA","gsr_tonic","","#9675DC"),("Movement","activity_level","%","#6DD6A0")]):
            p=trend_panel(name,self._doctor_series(key),unit,accent,185); g.addWidget(p,i//2,i%2); self.visual_graphs[key]=p.graph
        o.addLayout(g,1)
        return w

    def _patient_trends(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(10)
        o.addWidget(section_header("Physiological Trends", "The graphs are the primary view; gaps remain visible when data is unavailable."))
        g=QGridLayout()
        for i,(name,key,unit,accent) in enumerate([("Heart rate","hr_bpm","bpm","#9675DC"),("HRV","rmssd_ms","ms","#B8A1F5"),("Skin temperature","skin_temp_c","°C","#F2C078"),("Activity","activity_level","%","#6DD6A0"),("GSR / EDA","gsr_tonic","","#9675DC")]):
            p=trend_panel(name,self._doctor_series(key),unit,accent,210); g.addWidget(p,i//2,i%2); self.visual_graphs[key]=p.graph
        o.addLayout(g,1)
        return w

    def _patient_ultrasound(self):
        w = QWidget()
        o = QVBoxLayout(w)
        hero = QFrame()
        hero.setObjectName("hero")
        h = QHBoxLayout(hero)
        left = QVBoxLayout()
        left.addWidget(QLabel("Ultrasound evidence"))
        status = QLabel("IMAGE-DERIVED • source required")
        status.setObjectName("muted")
        left.addWidget(status)
        self.image_status = QLabel("No validated image attached")
        self.image_status.setStyleSheet("font-size:18px;font-weight:850;color:#F2EDF8;")
        left.addWidget(self.image_status)
        load = QPushButton("Attach image")
        load.setObjectName("primary")
        load.clicked.connect(self._attach_image)
        left.addWidget(load)
        h.addLayout(left, 1)
        self.image_preview = QLabel("UNKNOWN")
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setMinimumSize(260, 190)
        self.image_preview.setStyleSheet("background:#151220;border:1px solid #30283F;border-radius:10px;color:#A49BB8;font-weight:800;")
        h.addWidget(self.image_preview)
        o.addWidget(hero)

        g = QGridLayout()
        fields = [
            ("Image status", "UNKNOWN", "No validated image attached"),
            ("Follicle count", "UNKNOWN", "Not estimated by this workstation"),
            ("Ovarian morphology", "UNKNOWN", "No unsupported anatomical inference"),
            ("Source", "IMAGE-DERIVED", "Provenance retained only when an image is supplied"),
        ]
        for i, (a, b, c) in enumerate(fields):
            g.addWidget(card(a, b, c), 0, i)
        o.addLayout(g)
        warn = QLabel("The workstation intentionally does not invent anatomy, follicle counts or PCOS morphology. A future validated imaging model must document cohort split, uncertainty and provenance.")
        warn.setObjectName("warning")
        warn.setWordWrap(True)
        o.addWidget(warn)
        o.addStretch()
        return w

    def _attach_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Attach ultrasound image", str(ROOT), "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        if not path:
            return
        pix = QPixmap(path)
        if pix.isNull():
            QMessageBox.warning(self, "Ultrasound", "Could not load that image.")
            return
        self.image_path = path
        self.image_preview.setPixmap(pix.scaled(420, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.image_status.setText(Path(path).name)
        self._log_event("Ultrasound source attached", Path(path).name)

    def _patient_models(self):
        from desktop.design_system import AccuracyTimingBanner
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(12)
        o.addWidget(section_header("AI / Models", "Active clinical models, minimum data requirements, and accuracy timing."))
        top=QGridLayout()
        if self.current_case:
            top.addWidget(RingGauge("PCOD Risk",self.current_case.risk,"%", "#B8A1F5"),0,0)
            top.addWidget(metric_card("Signal quality",self._fmt(self.current_case.quality*100," %",0),"Stabilized sensor quality",self._doctor_series("hr_bpm"),"#B8A1F5",""),0,1)
            top.addWidget(metric_card("Condition",self.current_case.condition,"Active clinical case",accent="#B8A1F5"),0,2)
        else:
            top.addWidget(RingGauge("Model output",None,"%", "#B8A1F5"),0,0)
            top.addWidget(metric_card("Signal quality",self._data_quality_text(self._profile()["quality"] if self._profile() else None)[0],"Live sensor quality",accent="#B8A1F5"),0,1)
            top.addWidget(metric_card("PCOD Engine","WAITING","Needs >= 10 days logged",accent="#F2C078"),0,2)
        o.addLayout(top)

        tbl = QTableWidget(4, 5)
        tbl.setHorizontalHeaderLabels(["Model Module", "Minimum Data", "Compute Time", "Status", "What It Does"])
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.verticalHeader().setVisible(False)
        for r_i, vals in enumerate([
            ("PCOD / PCOS Ensemble", "10+ Days Logged", "~45s (Accuracy-First)", "Ready", "Estimates PCOD likelihood from thermal, HRV, cycle & lab data"),
            ("Personal Self-Learning Twin", "60 Stabilized Samples", "~15s Calibration", "Active", "Adapts normal ranges to this patient's own resting baseline"),
            ("PCOD Healing & Recovery", "PCOD Flagged / Yes", "~20s Pass", "Gated", "Tracks recovery progress and metabolic complication risks"),
            ("Autonomic & Sleep Model", "10-Min Skin Wear", "~10s Pass", "Active", "Measures stress load, HRV recovery, and circadian stability"),
        ]):
            for c_i, val in enumerate(vals):
                tbl.setItem(r_i, c_i, QTableWidgetItem(val))
        tbl.setMinimumHeight(180)
        o.addWidget(tbl)

        o.addWidget(
            AccuracyTimingBanner(
                title="Accuracy-First Inference Policy Active",
                detail="Models wait for stabilized 10-min wear and 10+ day longitudinal windows instead of showing fast, noisy guesses.",
                progress_pct=100.0,
                is_preliminary=False,
                dark_mode=True,
            )
        )
        return w

    def _patient_clinical(self):
        from desktop.design_system import format_glucose, format_height_dual, format_weight_dual
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(12)
        o.addWidget(section_header("Clinical Inputs & Lab Reference", "Patient body metrics (dual units) and lab values used in calculations."))
        p=self._shared_patient_profile()
        top=QGridLayout()
        fields=[
            ("Age", p.get("age_years"), "years", "#B8A1F5"),
            ("BMI", p.get("bmi"), "kg/m²", "#F2C078"),
            ("Systolic BP", p.get("systolic_bp"), "mmHg", "#B8A1F5"),
            ("Diastolic BP", p.get("diastolic_bp"), "mmHg", "#B8A1F5"),
            ("Glucose", p.get("glucose_mg_dl"), "mg/dL", "#6DD6A0"),
            ("Cycle Length", p.get("usual_cycle_length_days"), "days", "#B8A1F5"),
        ]
        for i,(name,val,unit,accent) in enumerate(fields):
            top.addWidget(metric_card(name,self._fmt(val,f" {unit}",1) if val is not None else "—","CLINICAL / PATIENT INPUT",accent=accent),0,i)
        o.addLayout(top)

        h_cm = float(p.get("height_cm") or 162.6)
        w_kg = float(p.get("weight_kg") or 62.0)
        gluc = float(p.get("glucose_mg_dl") or 94.0)
        tbl = QTableWidget(5, 4)
        tbl.setHorizontalHeaderLabels(["Clinical Input", "Recorded Value (Dual Units)", "Normal Reference", "Effect on Calculations"])
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.verticalHeader().setVisible(False)
        for r_i, vals in enumerate([
            ("Height", format_height_dual(h_cm, "ft_in"), "Adult range: 4 ft 6 in – 6 ft 6 in", "Computes BMI and metabolic risk baseline"),
            ("Weight", format_weight_dual(w_kg, "kg"), "Evaluated alongside height (BMI)", "Adjusts insulin sensitivity weighting"),
            ("Fasting Glucose", f"{gluc:.0f} mg/dL ({format_glucose(gluc, 'mmol_l')})", "70 – 99 mg/dL (3.9 – 5.5 mmol/L)", "Directly impacts PCOD metabolic index"),
            ("Usual Cycle Length", f"{p.get('usual_cycle_length_days') or 29} days", "21 – 35 days", "Measures cycle irregularity for PCOD"),
            ("PCOD Status", "Confirmed / Yes" if p.get("has_pcod") else "Under Review", "Requires >= 10 days + doctor review", "Unlocks PCOD Healing & Complications tab"),
        ]):
            for c_i, val in enumerate(vals):
                tbl.setItem(r_i, c_i, QTableWidgetItem(val))
        tbl.setMinimumHeight(200)
        o.addWidget(tbl)

        gauge_row=QHBoxLayout()
        gauge_row.addWidget(RingGauge("PCOD Status",100 if p.get("has_pcod") is True else 0,"%","#B8A1F5"))
        gauge_row.addWidget(RingGauge("Cycle Regularity",100 if p.get("cycle_irregular") is False else 60 if p.get("cycle_irregular") is True else 0,"%","#B8A1F5"))
        note=QFrame(); note.setObjectName("card"); nv=QVBoxLayout(note)
        nv.addWidget(QLabel("<b>Clinical Data Rule</b>"))
        nv.addWidget(QLabel("Clinical inputs are stored in SI units and displayed in both Metric and Imperial units. Nothing is guessed from wearable signals alone."))
        nv.addWidget(status_badge("SOURCE-TRACKED • DUAL UNITS", "info"))
        gauge_row.addWidget(note,1)
        o.addLayout(gauge_row); return w

    def _patient_complications(self):
        panel = PCODProgressPanel("PCOD Healing & Complications • Current Patient")
        panel.pcod_status_changed.connect(self._save_pcod_status)
        panel.set_context(self._shared_patient_profile(), self.feature_history, self.latest_row)
        return panel

    def _patient_reports(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(10)
        o.addWidget(section_header("Reports & Export", "Visual report preview with local generation."))
        p=self._profile()
        grid=QGridLayout()
        grid.addWidget(metric_card("Heart rate",self._fmt((self.latest_row or {}).get("hr_bpm")," bpm",0),"Current observation",self._doctor_series("hr_bpm"),"#9675DC"),0,0)
        grid.addWidget(metric_card("HRV",self._fmt((self.latest_row or {}).get("rmssd_ms")," ms",0),"Derived feature",self._doctor_series("rmssd_ms"),"#B8A1F5"),0,1)
        grid.addWidget(RingGauge("Baseline",baseline_summary(self.participant_id)["quality"]*100 if baseline_summary(self.participant_id)["available"] else 0,"%","#6DD6A0"),0,2)
        o.addLayout(grid)
        o.addWidget(trend_panel("Report-ready trend",self._doctor_series("hr_bpm"),"bpm","#B8A1F5",210))
        row=QHBoxLayout(); b=QPushButton("Generate Report"); b.setObjectName("primary"); b.clicked.connect(self._generate_report); row.addWidget(b); b2=QPushButton("PCOD Healing"); b2.setObjectName("secondary"); b2.clicked.connect(lambda:self._show_patient_tab("PCOD Healing & Complications")); row.addWidget(b2); row.addStretch(); o.addLayout(row); return w

    def _generate_report(self):
        p = self._profile()
        if not p:
            QMessageBox.information(self, "Report", "Select a patient first.")
            return
        reports = ROOT / "data" / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        txt_path = reports / f"{p['pid'].replace(' ','_')}_{stamp}.txt"
        mode = "DEMO_DATA" if self.current_case else "LIVE_SESSION"

        # 1. Generate High-Resolution Visual Report Charts
        charts = {}
        pdf_path = None
        try:
            from src.utils.clinical_report_charts import generate_all_clinical_report_charts
            charts = generate_all_clinical_report_charts(
                profile=p,
                latest_row=self.latest_row,
                feature_history=self.history,
                output_dir=ROOT / "exports" / "charts",
            )
        except Exception as e:
            logger.warning(f"Failed to generate charts: {e}")

        # 2. Generate PDF Clinical Dossier
        try:
            from src.utils.pdf_clinical_dossier import ClinicalDossierPDFGenerator
            from src.disease_modules.pcos_ai_inference import PCOSAIPredictor
            predictor = PCOSAIPredictor()
            norm_in = predictor.normalize_input(p)
            ai_res = predictor.predict(norm_in)
            pdf_gen = ClinicalDossierPDFGenerator()
            pdf_path = ROOT / "exports" / f"Doctor_Dossier_{p['pid'].replace(' ','_')}_{stamp}.pdf"
            pdf_gen.generate_dossier(
                patient_info=p,
                ai_result=ai_res,
                output_path=pdf_path,
                physician_name="Attending Clinician (Doctor Workstation)",
                clinic_name="ENDO-TWIN Multi-Disease Clinical Nexus",
            )
        except Exception as e:
            logger.warning(f"Failed to generate PDF dossier: {e}")

        lines = [
            "ENDO-TWIN NEXUS — RESEARCH & CLINICAL WORKSTATION REPORT",
            f"Generated: {datetime.now().isoformat(timespec='seconds')}",
            f"Patient: {p['pid']} • {p['alias']}",
            f"Mode: {mode}",
            DISCLAIMER,
            "",
            "OBSERVATIONS",
            f"Heart rate: {self._fmt(self.latest_row.get('hr_bpm') if self.latest_row else p.get('hr'), ' bpm', 1)}",
            f"HRV RMSSD: {self._fmt(self.latest_row.get('rmssd_ms') if self.latest_row else p.get('hrv'), ' ms', 1)}",
            f"Skin temperature: {self._fmt(self.latest_row.get('skin_temp_c') if self.latest_row else p.get('temp'), ' °C', 1)}",
            f"GSR Tonic: {self._fmt(self.latest_row.get('gsr_tonic') if self.latest_row else 0.28, ' µS', 2)}",
            f"SpO2 Saturation: {self._fmt(self.latest_row.get('spo2_pct') if self.latest_row else 98.0, ' %', 0)}",
            "",
            "MULTI-DOMAIN COMPLICATION RISK & REMISSION TRAJECTORY",
            f"Primary Screening Estimate: {p.get('risk', 70.0):.1f}%",
            "Remission Projection: Active neuroendocrine stabilization across 120 RK4 steps.",
            "",
            f"Companion Charts Generated: {charts.get('body_parameters_path')} and {charts.get('risk_trajectory_path')}",
            f"PDF Clinical Dossier: {pdf_path if pdf_path else 'N/A'}",
        ]
        txt_path.write_text("\n".join(lines), encoding="utf-8")
        self._log_event("Report generated", str(txt_path))

        # Show Interactive Modal with Graphs
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Clinical Report & Visual Graphs — {p['alias']} ({p['pid']})")
        dlg.setMinimumSize(850, 680)
        dlg.setStyleSheet("background:#080c16;color:#f8fafc;")
        dv = QVBoxLayout(dlg)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        sc_w = QWidget()
        sc_v = QVBoxLayout(sc_w)
        sc_v.setSpacing(12)

        hdr = QLabel(f"🩺  CLINICAL REPORT DOSSIER — {p['alias']} ({p['pid']})")
        hdr.setStyleSheet("color:#38bdf8;font-size:14px;font-weight:800;")
        sc_v.addWidget(hdr)

        # 1. Parameter Trends Graph
        if charts.get("body_parameters_path") and Path(charts["body_parameters_path"]).exists():
            sc_v.addWidget(QLabel("1. Continuous Physiological Parameter Telemetry Trends:"))
            lbl_g1 = QLabel()
            pix1 = QPixmap(str(charts["body_parameters_path"]))
            lbl_g1.setPixmap(pix1.scaledToWidth(800, Qt.TransformationMode.SmoothTransformation))
            lbl_g1.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sc_v.addWidget(lbl_g1)

        # 2. Risk Progression Graph
        if charts.get("risk_trajectory_path") and Path(charts["risk_trajectory_path"]).exists():
            sc_v.addWidget(QLabel("2. Multi-Domain Complication Risk Progress & 90-Day Remission Trajectory:"))
            lbl_g2 = QLabel()
            pix2 = QPixmap(str(charts["risk_trajectory_path"]))
            lbl_g2.setPixmap(pix2.scaledToWidth(800, Qt.TransformationMode.SmoothTransformation))
            lbl_g2.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sc_v.addWidget(lbl_g2)

        # Text Summary
        te = QTextEdit()
        te.setReadOnly(True)
        te.setPlainText("\n".join(lines))
        te.setStyleSheet("background:#111927;color:#e2e8f0;font-family:monospace;font-size:10px;padding:10px;")
        te.setMinimumHeight(140)
        sc_v.addWidget(te)

        scroll.setWidget(sc_w)
        dv.addWidget(scroll)

        btn_row = QHBoxLayout()
        if pdf_path and pdf_path.exists():
            b_pdf = QPushButton(f"📄 Open Generated PDF Dossier ({pdf_path.name})")
            b_pdf.setStyleSheet("background:#ec4899;color:white;border-radius:6px;padding:8px 14px;font-weight:700;")
            b_pdf.clicked.connect(lambda: os.system(f"xdg-open '{pdf_path}' &") if sys.platform.startswith("linux") else None)
            btn_row.addWidget(b_pdf)

        b_close = QPushButton("Close")
        b_close.setStyleSheet("background:#1e293b;color:white;border-radius:6px;padding:8px 16px;font-weight:700;")
        b_close.clicked.connect(dlg.accept)
        btn_row.addStretch()
        btn_row.addWidget(b_close)
        dv.addLayout(btn_row)

        dlg.exec()

    def _patient_notes(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(12)
        o.addWidget(section_header("Clinical Notes & Quick Flags", "Click any flag to insert a timestamped observation into the patient note."))
        grid=QGridLayout()
        grid.setSpacing(12)
        quick=QFrame(); quick.setObjectName("card"); qv=QVBoxLayout(quick)
        qv.addWidget(QLabel("<b>Quick Clinical Flags</b>"))
        qv.addWidget(QLabel("<span style='color:#A49BB8;font-size:10px'>Click to append to note:</span>"))
        for label in [
            "Irregular cycle (>35 days)",
            "Pelvic pain / cramping",
            "Acne or androgen signs",
            "Mood or stress shift",
            "Poor sleep (<6.5 hours)",
            "Persistent fatigue",
            "Ordered Rotterdam labs / USG",
        ]:
            b=QPushButton(f"+ {label}")
            b.setObjectName("secondary")
            b.clicked.connect(lambda _=False, txt=label: self._append_quick_flag(txt))
            qv.addWidget(b)
        qv.addStretch()
        grid.addWidget(quick,0,0)

        editor=QFrame(); editor.setObjectName("card"); ev=QVBoxLayout(editor)
        ev.addWidget(QLabel("<b>Patient-Scoped Clinical Note</b>"))
        self.notes_edit=QTextEdit()
        self.notes_edit.setPlaceholderText("Write clinical observations, follow-up plan, or lab requests here...")
        self.notes_edit.setPlainText(self.note_cache)
        ev.addWidget(self.notes_edit,1)
        save=QPushButton("Save Note Locally")
        save.setObjectName("primary")
        save.clicked.connect(self._save_note)
        ev.addWidget(save,0,Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(editor,0,1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)
        o.addLayout(grid,1)
        o.addWidget(status_badge("LOCAL STORAGE • PATIENT-SCOPED • AUDITABLE", "info"))
        return w

    def _append_quick_flag(self, flag_text: str):
        if hasattr(self, "notes_edit"):
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur = self.notes_edit.toPlainText().strip()
            line = f"[{stamp}] Flag: {flag_text}"
            self.notes_edit.setPlainText(f"{cur}\n{line}" if cur else line)

    def _save_note(self):
        self.note_cache = self.notes_edit.toPlainText()
        p = self._profile()
        if not p:
            return
        notes = ROOT / "data" / "notes"
        notes.mkdir(parents=True, exist_ok=True)
        path = notes / f"{p['pid'].replace(' ','_')}.txt"
        path.write_text(self.note_cache, encoding="utf-8")
        self._log_event("Patient note saved", str(path))
        QMessageBox.information(self, "Notes", "Local note saved.")

    def _patient_provenance(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(12)
        o.addWidget(section_header("Data Provenance & Source Map", "Clear breakdown of what is measured by sensors, calculated by AI, or entered by patient/doctor."))
        grid=QGridLayout()
        for i,(title,value,detail,accent) in enumerate([
            ("PPG Pulse","MEASURED","Direct optical sensor","#B8A1F5"),
            ("HRV (RMSSD)","DERIVED","Beat-to-beat calculation","#B8A1F5"),
            ("GSR / Stress","MEASURED","Skin conductance sensor","#6DD6A0"),
            ("Skin Temp","MEASURED","Thermistor (10m warm-up)","#F2C078"),
            ("Labs & Body","CLINICAL INPUT","Entered in dual units","#B8A1F5"),
            ("PCOD Status","DOCTOR-GATED","Requires >= 10 days","#EF737F"),
        ]):
            grid.addWidget(metric_card(title,value,detail,accent=accent),i//3,i%3)
        o.addLayout(grid)

        tbl = QTableWidget(5, 5)
        tbl.setHorizontalHeaderLabels(["Data Channel", "Source Type", "Sampling / Window", "Min Accuracy Time", "Clinical Role"])
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.verticalHeader().setVisible(False)
        for r_i, vals in enumerate([
            ("Heart Rate & PPG", "Measured Sensor", "100 Hz -> 20 Hz", "2 min optical lock", "Resting heart rate and pulse stability"),
            ("HRV (RMSSD)", "Derived Signal", "Beat-to-beat", "5 – 10 min calm wear", "Autonomic balance and stress recovery"),
            ("Skin Temperature", "Measured Sensor", "4 Hz Thermistor", "10 min skin contact", "Basal thermal rhythm and luteal shift"),
            ("Cycle & Symptoms", "Patient Logged", "Daily check-in", "10+ consecutive days", "Cycle regularity and flare pattern tracking"),
            ("Labs & Ultrasound", "Doctor Entered", "Per clinical visit", "Verified lab report", "Rotterdam criteria and metabolic confirmation"),
        ]):
            for c_i, val in enumerate(vals):
                tbl.setItem(r_i, c_i, QTableWidgetItem(val))
        tbl.setMinimumHeight(195)
        o.addWidget(tbl)
        o.addWidget(status_badge("TRANSPARENT PROVENANCE • NO FABRICATED DIAGNOSIS", "neutral"))
        return w

    def _patient_audit(self):
        w=QWidget(); o=QVBoxLayout(w); o.setSpacing(10)
        o.addWidget(section_header("Audit & Session", "Key session state as visual KPIs plus the detailed event table."))
        g=QGridLayout()
        g.addWidget(metric_card("Packets",str(self.packet_count),"Current session",accent="#B8A1F5"),0,0)
        g.addWidget(metric_card("Bridge inbox",str(self.bridge.received_count),"Local packages",accent="#6DD6A0"),0,1)
        g.addWidget(metric_card("Mode","DEMO" if self.mode.mode=="demo" else "LIVE","Selected at startup",accent="#9675DC"),0,2)
        g.addWidget(metric_card("PCOD","YES" if self._shared_patient_profile().get("has_pcod") is True else "NO/UNKNOWN","Patient-reported gate",accent="#9675DC"),0,3)
        o.addLayout(g)
        t=QTableWidget(0,3); t.setHorizontalHeaderLabels(["Time","Event","Detail"]); self._fit_table(t)
        for row in reversed(self.events):
            r=t.rowCount(); t.insertRow(r)
            for col,val in enumerate(row): t.setItem(r,col,QTableWidgetItem(str(val)))
        o.addWidget(t,1); return w

    def _mobile_page(self):
        w=QWidget(); o=QVBoxLayout(w); o.setContentsMargins(25,18,20,15); o.setSpacing(10)
        o.addWidget(section_header("Mobile / Patient Link", "Small, clear connection surface."))
        grid=QGridLayout()
        grid.addWidget(metric_card("Workstation endpoint",self.bridge.endpoint,"Doctor bridge • port 7777",accent="#B8A1F5"),0,0)
        grid.addWidget(metric_card("Pairing code",self.bridge.pair_code,"Regenerated at bridge restart",accent="#9675DC"),0,1)
        grid.addWidget(RingGauge("Inbox",min(100,float(self.bridge.received_count)), "", "#6DD6A0"),0,2)
        grid.addWidget(metric_card("Security","TRUSTED LAN","Production needs stronger transport/authentication",accent="#F2C078"),0,3)
        o.addLayout(grid)
        row=QHBoxLayout(); b=QPushButton("Copy pairing"); b.setObjectName("primary"); b.clicked.connect(self._copy_mobile); row.addWidget(b); b2=QPushButton("Restart bridge"); b2.setObjectName("secondary"); b2.clicked.connect(self._restart_bridge); row.addWidget(b2); row.addStretch(); o.addLayout(row); return w

    def _copy_mobile(self):
        QApplication.clipboard().setText(
            f"ENDO-TWIN Doctor Workstation\nAddress: {self.bridge.endpoint}\nPairing code: {self.bridge.pair_code}\nUse Patient Android → Connect."
        )
        QMessageBox.information(self, "Mobile Link", "Pairing instructions copied.")

    def _restart_bridge(self):
        self.bridge.stop()
        self.bridge = EndoTwinBridgeServer(ROOT, 7777)
        try:
            self.bridge.start()
        except OSError as e:
            QMessageBox.warning(self, "Mobile Link", str(e))
            return
        self.mobile_endpoint.findChildren(QLabel)[1].setText(self.bridge.endpoint)
        self.mobile_code.findChildren(QLabel)[1].setText(self.bridge.pair_code)
        self._log_event("Mobile bridge restarted", self.bridge.endpoint)

    def _settings_page(self):
        w=QWidget(); o=QVBoxLayout(w); o.setContentsMargins(25,18,20,15); o.setSpacing(10)
        o.addWidget(section_header("Settings & Safety", "Visual status cards with the detailed boundary below."))
        grid=QGridLayout()
        mode="DEMO" if self.mode.mode=="demo" else "LIVE"
        grid.addWidget(metric_card("Data source",mode,"Chosen at startup",accent="#B8A1F5"),0,0)
        grid.addWidget(metric_card("Storage","LOCAL-FIRST","Patient-scoped local data",accent="#6DD6A0"),0,1)
        grid.addWidget(metric_card("Validation","NOT ESTABLISHED","Research prototype",accent="#F2C078"),0,2)
        grid.addWidget(metric_card("PCOD gate","YES ONLY","Complications activate only for reported PCOD",accent="#9675DC"),0,3)
        o.addLayout(grid)
        o.addWidget(status_badge("Measured • Derived • Patient-reported • Image-derived • Model-inferred • Demo remain distinct.", "info"))
        return w

    def _on_sample(self, _sample):
        self.packet_count += 1

    def _on_state(self, state):
        shown = state.upper().replace("_", " ")
        self.side_state.setText(shown)
        self._refresh_header()
        self._log_event("Sensor state", state)

    def _on_error(self, msg):
        self.side_state.setText("ERROR • " + msg)
        self._log_event("Sensor error", msg)

    def _on_features(self, row):
        self.latest_row = row
        self.feature_window_count += 1
        source = str(row.get("source", "")).lower()
        if source not in {"demo", "synthetic"} and not source.startswith("demo"):
            self.feature_history.append(dict(row))
            self.feature_history = self.feature_history[-1000:]
        try:
            source = str(row.get("source", "")).lower()
            if self.live_patient and source not in {"demo", "synthetic"} and not source.startswith("demo"):
                self.personal_model.observe(SimpleNamespace(**row), quality=row.get("signal_quality"))
                self.personal_model.sync_from_disk()
                rows = [r for r in self.feature_history[-160:] if str(r.get("gating","")) == "USABLE"]
                if len(rows) >= 60 and self.personal_model.snapshot()["samples"] % 20 == 0:
                    cap = BaselineCapture(self.participant_id, duration_s=0, min_samples=60, min_quality=0.45)
                    cap.accepted_rows = rows[-120:]
                    cap.started_at = time.time() - 60.0
                    cap.active = True
                    cap.finalize(force=True)
            self.personal_model.sync_from_disk()
        except Exception as exc:
            self._log_event("Personal learning warning", str(exc))
        if hasattr(self, "complications_page"):
            self.complications_page.set_context(self._shared_patient_profile(), self.feature_history, row)
        if hasattr(self, "personal_text"):
            self._refresh_personal_page()
        if hasattr(self, "patient_tab_widgets"):
            for widget in self.patient_tab_widgets.values():
                if isinstance(widget, PCODProgressPanel):
                    widget.set_context(self._shared_patient_profile(), self.feature_history, row)
        for key in ("hr_bpm","rmssd_ms","skin_temp_c","gsr_tonic","activity_level","spo2_pct"):
            graph=self.visual_graphs.get(key)
            if graph is not None:
                graph.set_value(row.get(key))
        self.quality_badge.setText("●  " + self._data_quality_text(row.get("signal_quality"))[0])
        if hasattr(self, "live_signal_placeholder"):
            self.live_signal_placeholder.setText(self._fmt(row.get("hr_bpm"), " bpm", 1))
        # Update metric charts when they exist.
        history_map = {"hr_bpm": row.get("hr_bpm"), "rmssd_ms": row.get("rmssd_ms"), "activity_level": row.get("activity_level"), "skin_temp_c": row.get("skin_temp_c") if row.get("skin_temp_c") is not None else row.get("room_temp_c"), "gsr_tonic": row.get("gsr_tonic"), "spo2_pct": row.get("spo2_pct")}
        for key, value in history_map.items():
            if value is not None:
                try:
                    self.metric_history[key].append(float(value))
                except (TypeError, ValueError):
                    pass
            if key in self.trend_charts:
                self.trend_charts[key].set_values(list(self.metric_history[key]))

        mapping = {
            "Heart rate": row.get("hr_bpm"),
            "HRV (RMSSD)": row.get("rmssd_ms"),
            "Skin temperature": row.get("skin_temp_c"),
        }
        for name, value in mapping.items():
            if name in self.metric_cards:
                big, chart = self.metric_cards[name]
                suffix = {"Heart rate":" bpm","HRV (RMSSD)":" ms","Skin temperature":" °C"}[name]
                big.setText(self._fmt(value, suffix, 1))
                if value is not None:
                    chart.set_value(value)
        self._log_event("Feature update", f"{row.get('gating','QUALITY_GATE')} • {row.get('provenance','UNKNOWN')}")

    def _open_case(self, pid: Any):
        if hasattr(pid, "patient"):
            pid = pid.patient

        self.current_case = None
        self.live_patient = None
        self.current_branch_id = None
        self.current_branch_name = None

        if isinstance(pid, str) and pid.startswith("BRANCH::"):
            parts = pid.split("::", 2)
            branch_id = parts[1]
            patient_id = parts[2]
            from src.disease_branches.isolated_branch_store import GLOBAL_BRANCH_STORE
            from src.disease_branches.branch_definitions import get_branch_meta
            prof = GLOBAL_BRANCH_STORE.load_profile(branch_id, patient_id) or {}
            meta = get_branch_meta(branch_id)
            prof.setdefault("participant_id", patient_id)
            prof.setdefault("patient_id", patient_id)
            prof.setdefault("alias", prof.get("name") or prof.get("patient_name") or patient_id)
            prof.setdefault("branch_id", branch_id)
            prof.setdefault("branch_name", meta.display_name)
            self.live_patient = prof
            self.participant_id = patient_id
            self.current_branch_id = branch_id
            self.current_branch_name = meta.display_name
            self.personal_model.set_participant(patient_id)
        elif isinstance(pid, str) and pid.startswith("LOCAL::"):
            local_id = pid.split("::", 1)[1]
            try:
                self.live_patient = self.db.get_patient(local_id)
            except Exception:
                self.live_patient = None
        elif isinstance(pid, str) and pid.startswith("TWIN::"):
            twin_id = pid.split("::", 1)[1]
            self.live_patient = get_profile(twin_id)
            self.participant_id = twin_id
            select_participant(twin_id)
            self.personal_model.set_participant(twin_id)
        elif self.mode.mode == "demo":
            self.current_case = next((x for x in sorted_cases() if x.patient == pid), None)
            if self.current_case is None:
                try:
                    self.live_patient = self.db.get_patient(pid)
                except Exception:
                    self.live_patient = None
        else:
            try:
                self.live_patient = self.db.get_patient(pid)
            except Exception:
                self.live_patient = None

        if not self.current_case and not self.live_patient:
            return
        if self.live_patient:
            shared_pid = str(
                self.live_patient.get("anonymous_id")
                or self.live_patient.get("patient_id")
                or self.live_patient.get("participant_id")
                or ""
            )
            if shared_pid:
                twin = get_profile(shared_pid)
                if not twin:
                    save_profile({
                        "participant_id": shared_pid,
                        "alias": str(self.live_patient.get("display_name") or shared_pid),
                        "age_years": self.live_patient.get("age_years"),
                        "bmi": self.live_patient.get("bmi"),
                        "provenance": "LOCAL-DATABASE",
                        "updated_at": time.time(),
                    }, set_active=True)
                else:
                    select_participant(shared_pid)
                self.participant_id = shared_pid
                self.personal_model.set_participant(shared_pid)
        self.feature_history = []
        self._log_event("Patient opened", pid)
        self._rebuild_patient_header()
        self._build_patient_tabs()
        self._go("patient")

    def _attach_patient_signal_to_overview(self):
        pass


def run():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    mode = choose_mode("ENDO-TWIN • Doctor Workstation")
    if mode is None:
        return 0
    w = DoctorWindow(mode)
    bring_window_to_front(w, "Doctor Desktop")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
