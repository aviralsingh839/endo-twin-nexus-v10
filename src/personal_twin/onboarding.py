"""Personal Twin people/profile manager and onboarding wizard."""
from __future__ import annotations

import math
import sys
import time
import uuid

from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from src.personal_twin.profile_store import (
    append_event,
    get_learning,
    get_profile,
    list_profiles,
    load_state,
    remove_profile,
    resolve_patient_name,
    save_profile,
    select_participant,
    profile_summary,
)
from src.personal_twin.adaptive_model import PersonalAdaptiveModel
from src.ui.pcos_complication_panel import PCOSComplicationPanel


MULTI_PERSON_DISCLAIMER = (
    "Multiple people are supported, but each participant has a separate local profile, "
    "learning history and event stream. Only enter or review another person's data with "
    "their permission and according to your project's authorized workflow. Do not mix "
    "participants or treat another person's Personal Twin as your own."
)


class PersonalTwinOnboarding(QDialog):
    def __init__(self, participant_id: str | None = None, parent=None):
        super().__init__(parent)
        self.participant_id = participant_id
        self.setWindowTitle("ENDO-TWIN • Personal Twin Profile")
        self.setModal(True)
        self.setMinimumSize(760, 720)
        outer = QVBoxLayout(self)

        title = QLabel("Build / edit a Personal Twin")
        title.setStyleSheet("font-size:26px;font-weight:900;")
        outer.addWidget(title)
        intro = QLabel(
            "Profile data is stored locally and becomes the context shared by the "
            "Personal Twin, Unified Workstation, Doctor Workstation, Patient Workstation and ENDO-TWIN."
        )
        intro.setWordWrap(True)
        outer.addWidget(intro)

        # Tab 1 widgets: Identity & Body
        self.patient_name = QLineEdit()
        self.patient_name.setPlaceholderText("e.g. Niti Sharma")
        self.alias = QLineEdit()
        self.alias.setPlaceholderText("Optional nickname / short code")
        self.sex = QComboBox()
        self.sex.addItems(["Female", "Male", "Intersex / other", "Prefer not to say", "Unknown"])
        self.age = self._spin(10, 100, 17, 1)
        self.height = self._spin(100, 230, 165, 1)
        self.weight = self._spin(25, 250, 60, 1)
        self.waist = self._spin(0, 200, 0, 1, "Unknown")

        # Tab 2 widgets: Menstrual Cycle
        self.cycle = QComboBox()
        self.cycle.addItems(["Regular", "Irregular", "Unknown"])
        self.cycle_len = self._spin(0, 120, 28, 0, "Unknown")
        self.period_dur = self._spin(2, 14, 5, 0)
        self.days_since = self._spin(0, 365, 0, 0, "Unknown")
        self.ypm = self._spin(0, 80, 0, 1, "Unknown")

        # Tab 3 widgets: Vitals & Biomarkers
        self.sbp = self._spin(0, 250, 0, 1, "Unknown")
        self.dbp = self._spin(0, 150, 0, 1, "Unknown")
        self.glucose = self._spin(0, 600, 0, 1, "Unknown")
        self.hba1c = self._spin(0, 20, 0, 1, "Unknown")
        self.resting_hr = self._spin(0, 200, 0, 1, "Unknown")
        self.has_pcod = QComboBox()
        self.has_pcod.addItems(["Unknown", "Yes — patient reports PCOD/PCOS", "No — patient does not report PCOD/PCOS"])
        self.known_conditions = QLineEdit()
        self.known_conditions.setPlaceholderText("e.g. None, Hypothyroidism, etc.")
        self.medications = QLineEdit()
        self.medications.setPlaceholderText("e.g. None, Metformin, Inositol")

        # Tab 4 widgets: Sensor & Goals
        self.sensor_loc = QComboBox()
        self.sensor_loc.addItems(["Wrist - Ventral (Palmar)", "Wrist - Dorsal", "Finger", "Bicep", "Chest / Sternum", "Unknown"])
        self.fitzpatrick = QComboBox()
        self.fitzpatrick.addItems([
            "Type I (Very fair)", "Type II (Fair)", "Type III (Medium)",
            "Type IV (Olive / Moderately pigmented)", "Type V (Brown / Dark)", "Type VI (Very dark / Black)", "Unknown"
        ])
        self.fitness_tier = QComboBox()
        self.fitness_tier.addItems([
            "Sedentary (< 4,000 steps/day)", "Lightly active (4,000–7,000 steps/day)",
            "Moderately active (7,000–10,000 steps/day)", "Very active (> 10,000 steps/day)", "Unknown"
        ])
        self.step_goal = self._spin(0, 50000, 5000, 0)
        self.sleep_goal = self._spin(0, 24, 7.5, 1)
        self.actual_sleep = self._spin(0, 24, 0.0, 1, "Awaiting device / Not logged")

        tabs = QTabWidget()
        tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 8px 16px;
                font-weight: 700;
                font-size: 12px;
            }
        """)

        # Tab 1: 👤 Identity & Body Measurements
        t1 = QWidget()
        f1 = QFormLayout(t1)
        f1.setSpacing(10)
        f1.setContentsMargins(14, 14, 14, 14)
        f1.addRow("Patient Full Name:", self.patient_name)
        f1.addRow("Local Alias / Nickname:", self.alias)
        f1.addRow("Biological Sex:", self.sex)
        f1.addRow("Age (Years):", self.age)
        f1.addRow("Height (cm):", self.height)
        f1.addRow("Weight (kg):", self.weight)

        bmi_lbl = QLabel()
        bmi_lbl.setStyleSheet("font-weight:800;font-size:12px;")
        def recalc_bmi_onboard():
            h_m = self.height.value() / 100.0
            w_k = self.weight.value()
            if h_m > 0:
                b = w_k / (h_m * h_m)
                cat = "Underweight" if b < 18.5 else "Normal weight" if b < 25.0 else "Overweight" if b < 30.0 else "Obese"
                col = "#38bdf8" if b < 18.5 else "#34d399" if b < 25.0 else "#fbbf24" if b < 30.0 else "#ef4444"
                bmi_lbl.setText(f"<span style='color:{col};'>{b:.1f} kg/m² ({cat})</span>")
        self.height.valueChanged.connect(recalc_bmi_onboard)
        self.weight.valueChanged.connect(recalc_bmi_onboard)
        recalc_bmi_onboard()
        f1.addRow("Calculated BMI:", bmi_lbl)

        waist_box = QVBoxLayout()
        waist_hint = QLabel("📏 Enter in centimeters (cm). Guide: 26 in = 66 cm • 28 in = 71 cm • 30 in = 76 cm")
        waist_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        waist_box.addWidget(self.waist)
        waist_box.addWidget(waist_hint)
        f1.addRow("Waist Circumference (cm):", waist_box)
        tabs.addTab(t1, "👤 Identity & Body")

        # Tab 2: 🩸 Menstrual Cycle
        t2 = QWidget()
        v2 = QVBoxLayout(t2)
        v2.setContentsMargins(14, 14, 14, 14)
        v2.setSpacing(10)

        guide_banner = QFrame()
        guide_banner.setStyleSheet("background:#ec489915;border:1px solid #ec489944;border-radius:8px;padding:8px;")
        gb_lay = QVBoxLayout(guide_banner)
        gb_lay.setContentsMargins(10, 8, 10, 8)
        gb_lbl = QLabel(
            "<b>💡 Quick Cycle Guide (Easy to Understand):</b><br>"
            "• <b>Cycle Length:</b> Days from <b>Day 1 of one period</b> to <b>Day 1 of the NEXT period</b> (typically 28 days, normal 21–35d). <i>⚠️ Do NOT enter your period bleeding days here!</i><br>"
            "• <b>Period Duration:</b> How many days your menstrual bleeding lasts (usually 4 to 6 days)."
        )
        gb_lbl.setStyleSheet("color:#f472b6;font-size:11px;line-height:1.4;")
        gb_lay.addWidget(gb_lbl)
        v2.addWidget(guide_banner)

        f2 = QFormLayout()
        f2.setSpacing(10)
        v2.addLayout(f2)

        cirr_box = QVBoxLayout()
        cirr_hint = QLabel("Select 'Regular' if periods arrive predictably every month.")
        cirr_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        cirr_box.addWidget(self.cycle)
        cirr_box.addWidget(cirr_hint)
        f2.addRow("Cycle Regularity:", cirr_box)

        clen_box = QVBoxLayout()
        clen_hint = QLabel("🗓️ Full gap from period start to next period start (Standard: 28 days). NOT bleeding days.")
        clen_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        clen_box.addWidget(self.cycle_len)
        clen_box.addWidget(clen_hint)
        f2.addRow("Cycle Length (Days between periods):", clen_box)

        dur_box = QVBoxLayout()
        dur_hint = QLabel("🩸 How many days your menstrual bleeding lasts (Usually 4 to 6 days).")
        dur_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        dur_box.addWidget(self.period_dur)
        dur_box.addWidget(dur_hint)
        f2.addRow("Average Period Duration (Days):", dur_box)

        ds_box = QVBoxLayout()
        ds_hint = QLabel("📅 Days elapsed since Day 1 of your most recent period.")
        ds_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        ds_box.addWidget(self.days_since)
        ds_box.addWidget(ds_hint)
        f2.addRow("Days Since Last Period:", ds_box)

        ypm_box = QVBoxLayout()
        ypm_hint = QLabel("Years since first ever menstrual period.")
        ypm_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        ypm_box.addWidget(self.ypm)
        ypm_box.addWidget(ypm_hint)
        f2.addRow("Years Post-Menarche:", ypm_box)
        tabs.addTab(t2, "🩸 Menstrual Cycle")

        # Tab 3: 💓 Vitals & Clinical Biomarkers
        t3 = QWidget()
        f3 = QFormLayout(t3)
        f3.setSpacing(10)
        f3.setContentsMargins(14, 14, 14, 14)

        bp_box = QVBoxLayout()
        bp_row = QHBoxLayout()
        bp_row.addWidget(self.sbp)
        bp_row.addWidget(QLabel("/"))
        bp_row.addWidget(self.dbp)
        bp_row.addWidget(QLabel("mmHg"))
        bp_hint = QLabel("💓 Normal: 110–120 (Systolic) over 70–80 (Diastolic) mmHg.")
        bp_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        bp_box.addLayout(bp_row)
        bp_box.addWidget(bp_hint)
        f3.addRow("Resting Blood Pressure:", bp_box)

        glu_box = QVBoxLayout()
        glu_hint = QLabel("🩸 Overnight fasting blood sugar (Normal range: 70 to 99 mg/dL).")
        glu_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        glu_box.addWidget(self.glucose)
        glu_box.addWidget(glu_hint)
        f3.addRow("Fasting Glucose (mg/dL):", glu_box)

        a1c_box = QVBoxLayout()
        a1c_hint = QLabel("🧪 3-month sugar average (Normal: 4.5% to 5.4%).")
        a1c_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        a1c_box.addWidget(self.hba1c)
        a1c_box.addWidget(a1c_hint)
        f3.addRow("Recent HbA1c (%):", a1c_box)

        rhr_box = QVBoxLayout()
        rhr_hint = QLabel("💓 Normal resting heart rate: 60 to 80 bpm.")
        rhr_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        rhr_box.addWidget(self.resting_hr)
        rhr_box.addWidget(rhr_hint)
        f3.addRow("Resting Heart Rate baseline:", rhr_box)

        pcod_box = QVBoxLayout()
        pcod_hint = QLabel("🏥 Select 'No' if the patient is healthy and does NOT have PCOS/PMOS.")
        pcod_hint.setStyleSheet("color:#34d399;font-size:11px;font-weight:600;")
        pcod_box.addWidget(self.has_pcod)
        pcod_box.addWidget(pcod_hint)
        f3.addRow("Clinical PCOS Status:", pcod_box)

        f3.addRow("Known Conditions:", self.known_conditions)
        f3.addRow("Medications / Supplements:", self.medications)
        tabs.addTab(t3, "💓 Vitals & Biomarkers")

        # Tab 4: ⚙️ Sensor Setup & Health Goals
        t4 = QWidget()
        f4 = QFormLayout(t4)
        f4.setSpacing(10)
        f4.setContentsMargins(14, 14, 14, 14)
        f4.addRow("Sensor Wear Location:", self.sensor_loc)
        f4.addRow("Fitzpatrick Phototype:", self.fitzpatrick)
        f4.addRow("Activity / Fitness Profile:", self.fitness_tier)
        f4.addRow("Daily Step Goal:", self.step_goal)
        f4.addRow("Target Sleep Duration (h):", self.sleep_goal)
        f4.addRow("Actual Recorded Sleep (h):", self.actual_sleep)
        tabs.addTab(t4, "⚙️ Sensor & Goals")

        # Tab 5: ☁️ Cloud Login & Mobile Sync (links PC self-learned profile to Android + remote Doctor PC)
        t5 = QWidget()
        f5 = QFormLayout(t5)
        f5.setSpacing(10)
        f5.setContentsMargins(14, 14, 14, 14)
        self.cloud_url = QLineEdit("https://endo-twin-nexus-v10.onrender.com")
        self.cloud_username = QLineEdit()
        self.cloud_username.setPlaceholderText("e.g. ananya01 (used to log in on Android & PC)")
        self.cloud_password = QLineEdit()
        self.cloud_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.cloud_password.setPlaceholderText("Min 6 characters (never stored in plain text)")
        self.cloud_doctor = QLineEdit()
        self.cloud_doctor.setPlaceholderText("Optional: doctor's username (e.g. dr_sharma)")
        cloud_hint = QLabel(
            "☁️ Enter a Username & Password here to sync this self-learned profile to the cloud server.\n"
            "You can immediately log in on the Android app and Patient Workstation using the same credentials."
        )
        cloud_hint.setWordWrap(True)
        cloud_hint.setStyleSheet("color:#94a3b8;font-size:11px;")
        f5.addRow("Cloud Server URL:", self.cloud_url)
        f5.addRow("Login Username:", self.cloud_username)
        f5.addRow("Login Password:", self.cloud_password)
        f5.addRow("Link Doctor Username:", self.cloud_doctor)
        f5.addRow(cloud_hint)
        tabs.addTab(t5, "☁️ Cloud Login & Sync")

        outer.addWidget(tabs, 1)

        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setStyleSheet("color:#718096;")
        outer.addWidget(self.summary)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)

        self._load()

    def _spin(self, lo, hi, value, decimals, unknown=None):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setValue(value)
        w.setDecimals(decimals)
        if unknown is not None:
            w.setSpecialValueText(unknown)
        return w

    def _load(self):
        p = get_profile(self.participant_id) if self.participant_id else {}
        self.patient_name.setText(str(p.get("patient_name", p.get("alias", ""))))
        self.alias.setText(str(p.get("alias", "")))
        hp = p.get("has_pmos", p.get("has_pcod", p.get("has_pcos")))
        self.has_pcod.setCurrentIndex(1 if hp is True else 2 if hp is False else 0)
        self.sex.setCurrentText(str(p.get("sex", "Unknown")))
        for widget, key in [
            (self.age, "age_years"), (self.height, "height_cm"), (self.weight, "weight_kg"),
            (self.waist, "waist_cm"), (self.sbp, "systolic_bp"), (self.dbp, "diastolic_bp"),
            (self.glucose, "glucose_mg_dl"), (self.cycle_len, "usual_cycle_length_days"),
            (self.days_since, "days_since_last_period"), (self.ypm, "years_post_menarche"),
            (self.resting_hr, "resting_hr_bpm"), (self.step_goal, "step_goal"),
            (self.sleep_goal, "sleep_goal_h"), (self.actual_sleep, "actual_sleep_duration_h"),
            (self.hba1c, "hba1c_pct"), (self.period_dur, "period_duration_days"),
        ]:
            value = p.get(key)
            if value is not None:
                try:
                    widget.setValue(float(value))
                except Exception:
                    pass
        if hasattr(self, "period_dur") and p.get("period_duration_days") is None:
            if p.get("usual_cycle_length_days") and float(p.get("usual_cycle_length_days")) < 15:
                self.period_dur.setValue(float(p.get("usual_cycle_length_days")))
        if "fitzpatrick_scale" in p:
            self.fitzpatrick.setCurrentText(str(p["fitzpatrick_scale"]))
        if "sensor_wear_location" in p:
            self.sensor_loc.setCurrentText(str(p["sensor_wear_location"]))
        if "activity_fitness_tier" in p:
            self.fitness_tier.setCurrentText(str(p["activity_fitness_tier"]))
        self.known_conditions.setText(str(p.get("known_conditions") or ""))
        self.medications.setText(str(p.get("medications") or ""))
        if p.get("cloud_server_url"):
            self.cloud_url.setText(str(p["cloud_server_url"]))
        if p.get("cloud_username"):
            self.cloud_username.setText(str(p["cloud_username"]))
        if p.get("cloud_doctor_username"):
            self.cloud_doctor.setText(str(p["cloud_doctor_username"]))
        cyc = p.get("cycle_irregular")
        self.cycle.setCurrentText("Irregular" if cyc is True else "Regular" if cyc is False else "Unknown")
        self.summary.setText(profile_summary(p) if p else "New participant — enter the profile below.")

    def save(self):
        patient_name = self.patient_name.text().strip()
        if not patient_name:
            QMessageBox.warning(self, "Patient name required", "Enter the patient's name before saving this Personal Twin.")
            self.patient_name.setFocus()
            return
        pid = self.participant_id or ("PT-" + uuid.uuid4().hex[:10].upper())
        h = float(self.height.value())
        w = float(self.weight.value())
        bmi = w / ((h / 100.0) ** 2) if h > 0 else None
        cyc = self.cycle.currentText()
        is_pmos = True if self.has_pcod.currentIndex() == 1 else False if self.has_pcod.currentIndex() == 2 else None
        
        # Clinical sanity check: If user typed period bleeding days (e.g. 5) into cycle length and cycle is regular,
        # set cycle length to standard 28 days and period duration to the user's input.
        raw_cycle = int(self.cycle_len.value())
        user_period_dur = int(self.period_dur.value()) if hasattr(self, "period_dur") and self.period_dur.value() else 5
        if 0 < raw_cycle < 15 and cyc != "Irregular":
            final_cycle_len = 28
            final_period_dur = raw_cycle
        else:
            final_cycle_len = raw_cycle or None
            final_period_dur = user_period_dur

        profile = {
            "participant_id": pid,
            "patient_name": self.patient_name.text().strip() or self.alias.text().strip() or pid,
            "alias": self.alias.text().strip(),
            "sex": self.sex.currentText(),
            "has_pmos": is_pmos,
            "has_pcod": is_pmos,
            "age_years": float(self.age.value()),
            "height_cm": h,
            "weight_kg": w,
            "bmi": round(bmi, 2) if bmi and math.isfinite(bmi) else None,
            "waist_cm": float(self.waist.value()) or None,
            "systolic_bp": float(self.sbp.value()) or None,
            "diastolic_bp": float(self.dbp.value()) or None,
            "glucose_mg_dl": float(self.glucose.value()) or None,
            "cycle_irregular": True if cyc == "Irregular" else False if cyc == "Regular" else None,
            "usual_cycle_length_days": final_cycle_len,
            "period_duration_days": final_period_dur,
            "days_since_last_period": int(self.days_since.value()) or None,
            "years_post_menarche": float(self.ypm.value()) or None,
            "resting_hr_bpm": float(self.resting_hr.value()) or None,
            "fitzpatrick_scale": self.fitzpatrick.currentText() if self.fitzpatrick.currentText() != "Unknown" else None,
            "sensor_wear_location": self.sensor_loc.currentText() if self.sensor_loc.currentText() != "Unknown" else None,
            "activity_fitness_tier": self.fitness_tier.currentText() if self.fitness_tier.currentText() != "Unknown" else None,
            "step_goal": int(self.step_goal.value()) if self.step_goal.value() else 5000,
            "sleep_goal_h": float(self.sleep_goal.value()) if self.sleep_goal.value() else 7.5,
            "actual_sleep_duration_h": float(self.actual_sleep.value()) if hasattr(self, "actual_sleep") and self.actual_sleep.value() > 0 else None,
            "hba1c_pct": float(self.hba1c.value()) or None,
            "known_conditions": self.known_conditions.text().strip() or None,
            "medications": self.medications.text().strip() or None,
            "cloud_server_url": self.cloud_url.text().strip() or "https://endo-twin-nexus-v10.onrender.com",
            "cloud_username": self.cloud_username.text().strip().lower() or None,
            "cloud_doctor_username": self.cloud_doctor.text().strip().lower() or None,
            "provenance": "USER-ENTERED",
            "updated_at": time.time(),
        }

        cloud_status_note = ""
        c_user = self.cloud_username.text().strip()
        c_pass = self.cloud_password.text()
        if c_user and c_pass:
            try:
                from cloud_sync_server.pc_cloud_portal import register_or_sync_from_profile
                cloud_res = register_or_sync_from_profile(
                    profile,
                    username=c_user,
                    password=c_pass,
                    doctor_username=self.cloud_doctor.text().strip() or None,
                    server_url=self.cloud_url.text().strip() or "https://endo-twin-nexus-v10.onrender.com",
                )
                profile["cloud_patient_id"] = cloud_res["cloud_patient_id"]
                cloud_status_note = f" • ☁️ Cloud synced (@{cloud_res['username']})"
            except Exception as exc:
                cloud_status_note = f" • Cloud sync skipped offline ({exc})"

        save_profile(profile, set_active=True)
        append_event({"kind": "profile_saved", "participant_id": pid})
        self.participant_id = pid
        self.summary.setText("Saved locally • " + profile_summary(profile) + cloud_status_note)
        self.accept()


class PeopleManagerDialog(QDialog):
    """Top-level Self-Learning Model window with multi-person management."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ENDO-TWIN • Self-Learning Personal Twin")
        self.setModal(True)
        self.setMinimumSize(1000, 720)
        self.selected_id: str | None = None

        outer = QVBoxLayout(self)
        title = QLabel("Self-Learning Personal Twin")
        title.setStyleSheet("font-size:28px;font-weight:900;")
        outer.addWidget(title)
        desc = QLabel(
            "One local source of truth for patient profile + quality-gated longitudinal learning. "
            "The selected participant is synchronized to the desktop workstations."
        )
        desc.setWordWrap(True)
        outer.addWidget(desc)

        self.tabs = QTabWidget()
        outer.addWidget(self.tabs, 1)

        self.people_tab = QWidget()
        pbox = QVBoxLayout(self.people_tab)
        self.people_list = QListWidget()
        self.people_list.currentItemChanged.connect(self._selection_changed)
        pbox.addWidget(self.people_list, 1)

        buttons = QHBoxLayout()
        for text, handler in [
            ("＋ Add Person", self._add),
            ("✎ Edit Selected", self._edit),
            ("✓ Set Active", self._set_active),
            ("Remove", self._remove),
        ]:
            b = QPushButton(text)
            b.clicked.connect(handler)
            buttons.addWidget(b)
        buttons.addStretch()
        pbox.addLayout(buttons)

        disclaimer = QLabel(MULTI_PERSON_DISCLAIMER)
        disclaimer.setWordWrap(True)
        disclaimer.setObjectName("warning")
        pbox.addWidget(disclaimer)
        self.tabs.addTab(self.people_tab, "Multiple People / Profiles")

        self.learning_tab = QWidget()
        lbox = QVBoxLayout(self.learning_tab)
        self.learning_text = QLabel("Select a participant.")
        self.learning_text.setWordWrap(True)
        lbox.addWidget(self.learning_text, 1)
        refresh = QPushButton("Refresh learned data")
        refresh.clicked.connect(self._refresh_learning)
        lbox.addWidget(refresh)
        self.tabs.addTab(self.learning_tab, "Self-Learning Data")

        self.comp_tab = PCOSComplicationPanel("PCOS / Complication Context • Selected Person")
        self.tabs.addTab(self.comp_tab, "PCOS Complications")

        footer = QLabel(
            "All participant records are local-first and patient-scoped. "
            "The Personal Twin is a personalization layer, not a disease diagnosis."
        )
        footer.setWordWrap(True)
        outer.addWidget(footer)

        action = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok)
        action.button(QDialogButtonBox.StandardButton.Ok).setText("Continue to Unified Workstation")
        action.accepted.connect(self._continue)
        action.rejected.connect(self.reject)
        outer.addWidget(action)

        self._refresh_people()

    def _refresh_people(self):
        self.people_list.clear()
        profiles = list_profiles()
        for p in profiles:
            pid = str(p.get("participant_id"))
            alias = str(p.get("alias") or p.get("patient_name") or resolve_patient_name(pid, p))
            text = f"👤  {alias}"
            if p.get("_active"):
                text += "   (Active Profile)"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, pid)
            self.people_list.addItem(item)
        if self.people_list.count():
            self.people_list.setCurrentRow(0)
        self._refresh_learning()

    def _current_pid(self):
        item = self.people_list.currentItem()
        return str(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def _selection_changed(self, *_):
        self.selected_id = self._current_pid()
        self._refresh_learning()

    def _add(self):
        d = PersonalTwinOnboarding(parent=self)
        if d.exec() == QDialog.DialogCode.Accepted:
            self._refresh_people()

    def _edit(self):
        pid = self._current_pid()
        if not pid:
            QMessageBox.information(self, "People", "Select a person first.")
            return
        d = PersonalTwinOnboarding(pid, self)
        if d.exec() == QDialog.DialogCode.Accepted:
            self._refresh_people()

    def _set_active(self):
        pid = self._current_pid()
        if not pid:
            return
        select_participant(pid)
        self._refresh_people()

    def _remove(self):
        pid = self._current_pid()
        if not pid:
            return
        if len(list_profiles()) <= 1:
            QMessageBox.warning(self, "People", "Keep at least one local participant.")
            return
        p = get_profile(pid)
        answer = QMessageBox.question(self, "Remove person", f"Remove local profile {p.get('alias') or pid}? Learning data for this participant will also be removed.")
        if answer == QMessageBox.StandardButton.Yes:
            remove_profile(pid)
            self._refresh_people()

    def _refresh_learning(self):
        pid = self._current_pid()
        if not pid:
            self.learning_text.setText("No people configured. Add a participant.")
            self.comp_tab.set_context({}, None)
            return
        p = get_profile(pid)
        model = PersonalAdaptiveModel(pid)
        snap = model.snapshot()
        lines = [
            f"Participant: {pid}",
            f"Profile: {profile_summary(p)}",
            f"Learning samples: {snap['samples']:,}",
            f"Quality-weighted samples: {snap['quality_weighted_samples']:.2f}",
            "",
            "Learned reference:",
        ]
        for name, item in snap.get("metrics", {}).items():
            lines.append(f"{name}: mean={item['mean']:.3f} • std={item['std']:.3f} • samples={item['samples']:.1f} • latest={item['last']}")
        self.learning_text.setText("\n".join(lines))
        self.comp_tab.set_context({
            k: p.get(k) for k in (
                "age_years","bmi","systolic_bp","diastolic_bp",
                "glucose_mg_dl","cycle_irregular","usual_cycle_length_days",
                "days_since_last_period","years_post_menarche",
            )
        }, None)

    def _continue(self):
        pid = self._current_pid()
        if not pid:
            QMessageBox.warning(self, "Personal Twin", "Add a participant before continuing.")
            return
        select_participant(pid)
        self.selected_id = pid
        self.accept()


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    dlg = PeopleManagerDialog()
    result = dlg.exec()
    return 0 if result == QDialog.DialogCode.Accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
