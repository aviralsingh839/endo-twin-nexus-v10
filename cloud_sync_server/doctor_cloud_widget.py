"""Embedded PySide6 'Cloud Remote Patients' widget for the Doctor Workstation.

Lives inside the isolated `cloud_sync_server/` folder.
Lets a Doctor log into `https://endo-twin-nexus-v10.onrender.com` from anywhere
(with ZERO USB hardware attached), see every linked patient's exact `patient_id`,
self-learned baseline, live mobile BLE vitals, and server-computed 5-branch screenings.
"""

from __future__ import annotations

import datetime as _dt
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from client_sdk import CloudSyncClient, CloudSyncError  # noqa: E402

DEFAULT_CLOUD_URL = "https://endo-twin-nexus-v10.onrender.com"


def _fmt_ts(epoch_s: int | float | None) -> str:
    if not epoch_s:
        return "—"
    try:
        return _dt.datetime.fromtimestamp(float(epoch_s)).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(epoch_s)


class CloudRemotePatientsWidget(QWidget):
    """Doctor-only remote patient viewer connected to the live Render Cloud Sync Server."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.client: CloudSyncClient | None = None
        self.doctor_user: dict[str, Any] | None = None
        self.patients_cache: list[dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # Header
        hdr = QLabel("☁️ Cloud Remote Patients (No USB Needed)")
        hdr.setStyleSheet("font-size:20px;font-weight:800;")
        root.addWidget(hdr)

        sub = QLabel(
            "Log in with your Doctor account to view linked patients at home — including their exact Patient ID, "
            "PC self-learned baseline, live ESP32-S3 Bluetooth vitals, and server-computed 5-branch screenings."
        )
        sub.setWordWrap(True)
        sub.setObjectName("muted")
        root.addWidget(sub)

        # Login / Connection bar
        auth_card = QFrame()
        auth_card.setObjectName("card")
        auth_layout = QVBoxLayout(auth_card)
        auth_layout.setContentsMargins(14, 12, 14, 12)
        auth_layout.setSpacing(8)

        form_row = QHBoxLayout()
        self.url_in = QLineEdit(DEFAULT_CLOUD_URL)
        self.url_in.setPlaceholderText("Cloud Server URL")
        self.user_in = QLineEdit()
        self.user_in.setPlaceholderText("Doctor Username (e.g. dr_sharma)")
        self.pass_in = QLineEdit()
        self.pass_in.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_in.setPlaceholderText("Doctor Password")
        self.pass_in.returnPressed.connect(self._login)

        form_row.addWidget(QLabel("Server:"))
        form_row.addWidget(self.url_in, 2)
        form_row.addWidget(QLabel("Doctor:"))
        form_row.addWidget(self.user_in, 1)
        form_row.addWidget(QLabel("Password:"))
        form_row.addWidget(self.pass_in, 1)
        auth_layout.addLayout(form_row)

        btn_row = QHBoxLayout()
        self.btn_login = QPushButton("Log In as Doctor")
        self.btn_login.setObjectName("primary")
        self.btn_login.clicked.connect(self._login)

        self.btn_register = QPushButton("Register New Doctor Account")
        self.btn_register.setObjectName("secondary")
        self.btn_register.clicked.connect(self._register_doctor)

        self.btn_refresh = QPushButton("Refresh Patients")
        self.btn_refresh.setObjectName("secondary")
        self.btn_refresh.setEnabled(False)
        self.btn_refresh.clicked.connect(self._refresh_patients)

        self.auto_refresh_cb = QCheckBox("Auto-refresh every 15s")
        self.auto_refresh_cb.setChecked(True)
        self.auto_refresh_cb.toggled.connect(self._sync_timer)

        self.status_lbl = QLabel("Not signed in — enter your Doctor username & password above.")
        self.status_lbl.setObjectName("muted")

        btn_row.addWidget(self.btn_login)
        btn_row.addWidget(self.btn_register)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addWidget(self.auto_refresh_cb)
        btn_row.addStretch()
        auth_layout.addLayout(btn_row)
        auth_layout.addWidget(self.status_lbl)
        root.addWidget(auth_card)

        # Master-Detail splitter: Linked Patients list | Patient Cloud Twin Details
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_box = QWidget()
        lv = QVBoxLayout(left_box)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(QLabel("Linked Remote Patients (click to inspect)"))
        self.patient_list = QListWidget()
        self.patient_list.currentRowChanged.connect(self._on_patient_selected)
        lv.addWidget(self.patient_list, 1)
        splitter.addWidget(left_box)

        right_box = QWidget()
        rv = QVBoxLayout(right_box)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.addWidget(QLabel("Selected Patient Cloud Twin, Patient ID & Live Mobile Readings"))
        self.detail_view = QTextEdit()
        self.detail_view.setReadOnly(True)
        self.detail_view.setPlaceholderText(
            "Sign in as a Doctor and click a linked patient on the left to inspect:\n"
            "• Exact Patient ID (PT-XXXXXXXX)\n"
            "• PC Self-Learned Personal Baseline\n"
            "• Server-Computed 5-Branch Screenings & Personal Z-Scores\n"
            "• Live ESP32-S3 Bluetooth Vitals uploaded from their phone at home"
        )
        rv.addWidget(self.detail_view, 1)
        splitter.addWidget(right_box)
        splitter.setSizes([320, 640])

        root.addWidget(splitter, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(15_000)
        self.timer.timeout.connect(self._refresh_patients)

    def _sync_timer(self) -> None:
        if self.client is not None and self.auto_refresh_cb.isChecked():
            self.timer.start()
        else:
            self.timer.stop()

    def _login(self) -> None:
        url = self.url_in.text().strip() or DEFAULT_CLOUD_URL
        username = self.user_in.text().strip()
        password = self.pass_in.text()
        if not username or not password:
            QMessageBox.warning(self, "Credentials required", "Enter your Doctor username and password.")
            return
        self.status_lbl.setText("Connecting to cloud server (Render may take ~20s on first wake)…")
        try:
            c = CloudSyncClient(url, timeout=35)
            res = c.login(username, password)
            if res["user"]["role"] != "doctor":
                QMessageBox.warning(
                    self,
                    "Doctor account required",
                    f"@{username} is a patient account. Please log in with a Doctor account.",
                )
                self.status_lbl.setText("Login rejected: Doctor role required.")
                return
            self.client = c
            self.doctor_user = res["user"]
            self.btn_refresh.setEnabled(True)
            self.status_lbl.setText(f"☁️ Connected as Doctor @{res['user']['username']} ({url})")
            self._sync_timer()
            self._refresh_patients()
        except Exception as exc:
            self.status_lbl.setText(f"Login failed: {exc}")
            QMessageBox.warning(self, "Cloud Login Failed", str(exc))

    def _register_doctor(self) -> None:
        url = self.url_in.text().strip() or DEFAULT_CLOUD_URL
        username = self.user_in.text().strip()
        password = self.pass_in.text()
        if len(username) < 3 or len(password) < 6:
            QMessageBox.warning(
                self,
                "Invalid credentials",
                "Username must be at least 3 characters and password at least 6 characters.",
            )
            return
        try:
            c = CloudSyncClient(url, timeout=35)
            res = c.register(username, password, role="doctor", display_name=username)
            self.client = c
            self.doctor_user = res["user"]
            self.btn_refresh.setEnabled(True)
            self.status_lbl.setText(
                f"☁️ Registered & signed in as Doctor @{res['user']['username']}. "
                f"Patients can now link to '{res['user']['username']}' when creating their profile!"
            )
            self._sync_timer()
            self._refresh_patients()
        except Exception as exc:
            self.status_lbl.setText(f"Registration failed: {exc}")
            QMessageBox.warning(self, "Doctor Registration Failed", str(exc))

    def _refresh_patients(self) -> None:
        if not self.client:
            return
        try:
            selected_pid = None
            cur_row = self.patient_list.currentRow()
            if 0 <= cur_row < len(self.patients_cache):
                selected_pid = self.patients_cache[cur_row].get("patient_id")

            pts = self.client.list_doctor_patients().get("patients", [])
            self.patients_cache = pts
            self.patient_list.blockSignals(True)
            self.patient_list.clear()
            restore_row = -1
            for idx, p in enumerate(pts):
                pid = p.get("patient_id", "—")
                latest = p.get("latest_assessment")
                latest_txt = (
                    f"{latest['branch_id'].upper()} {int(latest['risk_score'] * 100)}%"
                    if latest
                    else "No screening yet"
                )
                label = f"{p.get('display_name', p.get('username'))}  (@{p.get('username')})\nID: {pid}  •  {latest_txt}"
                item = QListWidgetItem(label)
                self.patient_list.addItem(item)
                if pid == selected_pid:
                    restore_row = idx
            self.patient_list.blockSignals(False)

            doc_name = (self.doctor_user or {}).get("username", "doctor")
            self.status_lbl.setText(
                f"☁️ Doctor @{doc_name} • {len(pts)} linked remote patient(s) • Last synced {_fmt_ts(_dt.datetime.now().timestamp())}"
            )
            if restore_row >= 0:
                self.patient_list.setCurrentRow(restore_row)
            elif pts:
                self.patient_list.setCurrentRow(0)
            else:
                self.detail_view.setPlainText(
                    f"No patients are linked to Doctor '@{doc_name}' yet.\n\n"
                    f"How to link a patient:\n"
                    f"1. When creating a patient's self-learned profile on PC (Tab 5: Cloud Login & Sync), "
                    f"enter '{doc_name}' in 'Link Doctor Username'.\n"
                    f"2. Or on the Android app when creating a patient account, enter '{doc_name}' in 'Doctor Username'."
                )
        except CloudSyncError as exc:
            self.status_lbl.setText(f"Cloud sync error: {exc.message}")
        except Exception as exc:
            self.status_lbl.setText(f"Cloud sync offline/error: {exc}")

    def _on_patient_selected(self, row: int) -> None:
        if not self.client or row < 0 or row >= len(self.patients_cache):
            return
        p = self.patients_cache[row]
        pid = p.get("patient_id")
        if not pid:
            return
        try:
            summary = self.client.get_summary(pid)
            baseline = (summary.get("baseline") or {}).get("metrics") or {}
            comps = summary.get("recent_computations") or []
            events = summary.get("recent_events") or []

            lines = [
                f"PATIENT NAME : {p.get('display_name')} (@{p.get('username')})",
                f"PATIENT ID   : {pid}",
                f"BASELINE     : {'Self-Learned Synced' if baseline else 'Not synced yet'}",
                "=" * 64,
                "",
                "1) PC SELF-LEARNED PERSONAL BASELINE",
            ]
            if not baseline:
                lines.append("   No PC baseline uploaded yet.")
            else:
                for k, v in baseline.items():
                    if isinstance(v, dict):
                        lines.append(f"   • {k}: mean={v.get('mean')}  (std={v.get('std')})")
                    else:
                        lines.append(f"   • {k}: {v}")

            lines.append("")
            lines.append(f"2) SERVER-COMPUTED 5-BRANCH SCREENINGS ({len(comps)})")
            if not comps:
                lines.append("   No branch screenings computed yet.")
            else:
                for c in comps[:10]:
                    drivers = ", ".join(d.get("label", "") for d in c.get("top_drivers", [])[:3])
                    z = c.get("personal_z_scores") or {}
                    lines.append(
                        f"   • [{_fmt_ts(c.get('computed_at'))}] {c['branch_id'].upper()}: "
                        f"{int(c['risk_score'] * 100)}% ({c.get('uncertainty_band')})"
                    )
                    if drivers:
                        lines.append(f"       Drivers : {drivers}")
                    if z:
                        lines.append(f"       Z-scores: {z}")

            lines.append("")
            lines.append(f"3) LIVE MOBILE ESP32-S3 BLE VITALS & SYNCED EVENTS ({len(events)})")
            if not events:
                lines.append("   No mobile wearable or cycle events synced yet.")
            else:
                for ev in events[:15]:
                    pl = ev.get("payload") or {}
                    ev_type = ev.get("event_type", "event")
                    if ev_type == "wearable_ble":
                        hr = pl.get("resting_hr", "—")
                        temp = pl.get("bbt_c", "—")
                        gsr = pl.get("gsr", "—")
                        rr = pl.get("rr_interval_ms", "—")
                        lines.append(
                            f"   • [{_fmt_ts(ev.get('recorded_at'))}] BLE VITALS → HR: {hr} bpm | RR: {rr} ms | Skin Temp: {temp} °C | GSR: {gsr}"
                        )
                    else:
                        lines.append(f"   • [{_fmt_ts(ev.get('recorded_at'))}] {ev_type.upper()} ({ev.get('source_device')}): {pl}")

            lines.append("")
            lines.append("DISCLAIMER: Research & risk-screening prototype — NOT a medical device.")
            self.detail_view.setPlainText("\n".join(lines))
        except Exception as exc:
            self.detail_view.setPlainText(f"Could not fetch patient summary for {pid}:\n{exc}")
