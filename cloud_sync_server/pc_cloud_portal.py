#!/usr/bin/env python3
"""PC Cloud Login & Sync Helper for ENDO-TWIN NEXUS (PySide6).

Lives inside the isolated `cloud_sync_server/` folder.
Provides:
  1. `register_or_sync_from_profile(...)` — called automatically when creating/updating a
     self-learned Personal Twin profile on PC with username + password.
  2. `CloudLoginDialog` — reusable PySide6 dialog for Patient PC login or Doctor PC remote view.
  3. Standalone launcher: `python3 cloud_sync_server/pc_cloud_portal.py`
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from client_sdk import CloudSyncClient, CloudSyncError  # noqa: E402

DEFAULT_CLOUD_URL = "https://endo-twin-nexus-v10.onrender.com"


def profile_to_baseline_metrics(profile: dict[str, Any]) -> dict[str, dict[str, float]]:
    """Extract numeric self-learned/profile baseline metrics for Cloud Sync."""
    metrics: dict[str, dict[str, float]] = {}
    mapping = [
        ("resting_hr_bpm", "resting_hr", 4.0),
        ("bmi", "bmi", 1.5),
        ("usual_cycle_length_days", "cycle_days", 2.5),
        ("glucose_mg_dl", "fasting_glucose", 6.0),
        ("hba1c_pct", "hba1c", 0.3),
    ]
    for src_key, dst_key, default_std in mapping:
        val = profile.get(src_key)
        if val is not None:
            try:
                f = float(val)
                if f > 0:
                    metrics[dst_key] = {"mean": round(f, 2), "std": default_std}
            except (TypeError, ValueError):
                pass
    if "hrv_rmssd" not in metrics:
        metrics["hrv_rmssd"] = {"mean": 48.0, "std": 8.0}
    if "bbt_c" not in metrics:
        metrics["bbt_c"] = {"mean": 36.55, "std": 0.15}
    return metrics


def register_or_sync_from_profile(
    profile: dict[str, Any],
    *,
    username: str,
    password: str,
    doctor_username: str | None = None,
    server_url: str = DEFAULT_CLOUD_URL,
) -> dict[str, Any]:
    """Register (or log in & update baseline) on the live Cloud Sync server."""
    client = CloudSyncClient(server_url or DEFAULT_CLOUD_URL, timeout=35)
    baseline = profile_to_baseline_metrics(profile)
    display_name = str(profile.get("patient_name") or profile.get("alias") or username)
    try:
        res = client.register(
            username=username,
            password=password,
            role="patient",
            display_name=display_name,
            doctor_username=doctor_username or None,
            baseline=baseline,
        )
        return {
            "ok": True,
            "mode": "registered",
            "cloud_patient_id": res["user"]["patient_id"],
            "username": res["user"]["username"],
            "server_url": client.base_url,
        }
    except CloudSyncError as exc:
        if "already exists" in exc.message.lower():
            login_res = client.login(username, password)
            client.push_baseline(baseline, source="pc_self_learned")
            if doctor_username:
                try:
                    client.link_doctor(doctor_username)
                except CloudSyncError:
                    pass
            return {
                "ok": True,
                "mode": "synced_existing",
                "cloud_patient_id": login_res["user"]["patient_id"],
                "username": login_res["user"]["username"],
                "server_url": client.base_url,
            }
        raise


def launch_standalone_portal() -> None:
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QTextEdit,
        QVBoxLayout,
    )

    app = QApplication.instance() or QApplication(sys.argv)
    dlg = QDialog()
    dlg.setWindowTitle("ENDO-TWIN NEXUS — PC Cloud Login & Remote Doctor Sync")
    dlg.resize(620, 520)

    root = QVBoxLayout(dlg)
    header = QLabel("☁️ ENDO-TWIN Cloud Sync Portal (Patient PC & Remote Doctor PC)")
    header.setStyleSheet("font-size:15px;font-weight:700;")
    root.addWidget(header)

    form = QFormLayout()
    url_in = QLineEdit(DEFAULT_CLOUD_URL)
    role_in = QComboBox()
    role_in.addItems(["patient", "doctor"])
    user_in = QLineEdit()
    user_in.setPlaceholderText("e.g. ananya01 or dr_sharma")
    pass_in = QLineEdit()
    pass_in.setEchoMode(QLineEdit.EchoMode.Password)
    pass_in.setPlaceholderText("min 6 characters")
    doc_in = QLineEdit()
    doc_in.setPlaceholderText("Optional: doctor username (for patient registration)")
    form.addRow("Cloud Server URL:", url_in)
    form.addRow("Role (for Register):", role_in)
    form.addRow("Username:", user_in)
    form.addRow("Password:", pass_in)
    form.addRow("Link Doctor Username:", doc_in)
    root.addLayout(form)

    btns = QHBoxLayout()
    btn_login = QPushButton("Log In & Pull Cloud Data")
    btn_reg = QPushButton("Create Cloud Account")
    btns.addWidget(btn_login)
    btns.addWidget(btn_reg)
    root.addLayout(btns)

    output = QTextEdit()
    output.setReadOnly(True)
    output.setPlaceholderText("Synced self-learned baseline, mobile readings, or linked patients will appear here…")
    root.addWidget(output, 1)

    def do_login() -> None:
        try:
            c = CloudSyncClient(url_in.text().strip(), timeout=35)
            res = c.login(user_in.text().strip(), pass_in.text())
            role = res["user"]["role"]
            if role == "doctor":
                pts = c.list_doctor_patients()["patients"]
                lines = [f"Logged in as DOCTOR: {res['user']['display_name']} ({len(pts)} linked patients)", ""]
                for p in pts:
                    latest = p.get("latest_assessment")
                    latest_str = (
                        f"{latest['branch_id'].upper()} {int(latest['risk_score']*100)}% ({latest['uncertainty_band']})"
                        if latest
                        else "No mobile screenings yet"
                    )
                    lines.append(f"• {p['display_name']} (@{p['username']} / {p['patient_id']}) — {latest_str}")
                output.setPlainText("\n".join(lines))
            else:
                summary = c.get_summary()
                base = (summary.get("baseline") or {}).get("metrics") or {}
                comps = summary.get("recent_computations") or []
                evs = summary.get("recent_events") or []
                lines = [
                    f"Logged in as PATIENT: {res['user']['display_name']} ({res['user']['patient_id']})",
                    f"Self-learned baseline metrics: {base}",
                    f"Synced server computations: {len(comps)} | Synced mobile events: {len(evs)}",
                    "",
                ]
                for cmp in comps[:8]:
                    lines.append(
                        f"• {cmp['branch_id'].upper()}: {int(cmp['risk_score']*100)}% ({cmp['uncertainty_band']}) | Z-scores: {cmp['personal_z_scores']}"
                    )
                output.setPlainText("\n".join(lines))
        except Exception as exc:
            QMessageBox.warning(dlg, "Cloud Login Failed", str(exc))

    def do_register() -> None:
        try:
            c = CloudSyncClient(url_in.text().strip(), timeout=35)
            res = c.register(
                user_in.text().strip(),
                pass_in.text(),
                role=role_in.currentText(),
                display_name=user_in.text().strip(),
                doctor_username=doc_in.text().strip() or None,
            )
            output.setPlainText(f"Account created successfully!\n{res['user']}\nYou can now log in on Android with the same username & password.")
        except Exception as exc:
            QMessageBox.warning(dlg, "Registration Failed", str(exc))

    btn_login.clicked.connect(do_login)
    btn_reg.clicked.connect(do_register)

    dlg.exec()


if __name__ == "__main__":
    launch_standalone_portal()
