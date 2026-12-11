# ENDO-TWIN NEXUS — Complete UI Reference Blueprint Index (52 Screens + 25 SVGs)

This directory contains **pixel-exact, zero-emoji, 1600×900 PNG reference blueprints** for **every tab and subtab** across all three ENDO-TWIN NEXUS workstations, plus **25 production-ready `.svg` files** (brand logo + 24 uniform `1.5px` stroke medical UI icons) in `docs/ui_references/icons/`.

Coding agents implementing or refactoring the PySide6 / web UI should follow these reference blueprints and design tokens strictly.

---

## Design Tokens
- **Canvas**: `#F8FAFC` | **Card**: `#FFFFFF` (`1px solid #E2E8F0`, `12px` radius)
- **Primary Accent (Clinical Teal)**: `#0D9488` | **Secondary Accent (Calm Indigo)**: `#4F46E5`
- **Doctor Header / Navy**: `#0F172A`
- **Semantic**: Healthy `#059669` | Caution `#D97706` | Alert `#DC2626` | Muted `#64748B`
- **Default Display Mode**: `Normal Person View (Default)` (configurable in `Settings -> Profile & Preferences`)
- **Unit Conversions**: `ft & in | cm`, `kg | lb`, `°C | °F`, `mg/dL | mmol/L` with inline `Example:` hints and `(i)` calculation-impact popovers on every input and metric.
- **Accuracy-First Gates**: Minimum `10-minute` stabilized skin-contact wear for HRV/Temp/GSR; minimum `10-day` longitudinal timeline for high-confidence PCOD/PCOS estimation.

---

## 0. Brand Identity & Production SVG Assets
- **Sheet**: `docs/ui_references/00_brand_logo_and_icons.png`
- **Logo SVG**: `docs/ui_references/icons/logo_endo_twin_nexus.svg`
- **24 UI Icon SVGs**: `docs/ui_references/icons/icon_*.svg` (`dashboard`, `disease_care`, `vitals`, `wearable`, `history`, `cycle`, `hormone_twin`, `fertility`, `trends`, `recovery`, `daily_log`, `nutrition`, `sleep`, `meds`, `goals`, `reports`, `doctor_share`, `clinics`, `community`, `settings`, `privacy`, `self_learning`, `timeline_10d`, `info`)

---

## A. Patient Workstation (`desktop/patient_app/main.py` & `disease_branch_views.py`) — 32 Screens
| # | Hub / Section | Tab / Subtab | Reference Blueprint |
|---|---|---|---|
| 01 | Dashboard | Home Dashboard (Normal Person View Default) | `patient/01_dashboard.png` |
| 02 | Disease Care | PCOS / PCOD Branch | `patient/02_disease_pcos.png` |
| 03 | Disease Care | Endometriosis Branch | `patient/03_disease_endometriosis.png` |
| 04 | Disease Care | Diabetes / Glycemic Branch | `patient/04_disease_diabetes.png` |
| 05 | Disease Care | Thyroid Branch | `patient/05_disease_thyroid.png` |
| 06 | Disease Care | Autonomic / POTS Branch | `patient/06_disease_pots.png` |
| 07 | Hub 1: Live Vitals & Sensor | Live Vitals Waveform | `patient/07_hub1_live_waveform.png` |
| 08 | Hub 1: Live Vitals & Sensor | Wearable Hardware | `patient/08_hub1_wearable_hardware.png` |
| 09 | Hub 1: Live Vitals & Sensor | Sensor Data History | `patient/09_hub1_sensor_history.png` |
| 10 | Hub 1: Live Vitals & Sensor | Cycle & Symptoms | `patient/10_hub1_cycle_symptoms.png` |
| 11 | Hub 2: Hormone Intelligence | Health Assessment | `patient/11_hub2_health_assessment.png` |
| 12 | Hub 2: Hormone Intelligence | Hormone Cycle Simulator | `patient/12_hub2_hormone_simulator.png` |
| 13 | Hub 2: Hormone Intelligence | Period & Fertility Forecast | `patient/13_hub2_fertility_forecast.png` |
| 14 | Hub 2: Hormone Intelligence | Trends & Progress | `patient/14_hub2_trends_progress.png` |
| 15 | Hub 2: Hormone Intelligence | Recovery & Healing | `patient/15_hub2_recovery_healing.png` |
| 16 | Hub 2: Hormone Intelligence | Peer Comparisons | `patient/16_hub2_peer_comparisons.png` |
| 17 | Hub 3: Daily Habits | Daily Log | `patient/17_hub3_daily_log.png` |
| 18 | Hub 3: Daily Habits | Nutrition & Meals | `patient/18_hub3_nutrition.png` |
| 19 | Hub 3: Daily Habits | Sleep & Stress Relief | `patient/19_hub3_sleep_stress.png` |
| 20 | Hub 3: Daily Habits | Supplements & Meds | `patient/20_hub3_meds.png` |
| 21 | Hub 3: Daily Habits | Goals & Action Plans | `patient/21_hub3_goals.png` |
| 22 | Hub 4: Doctor Connect | Health Summaries & PDF | `patient/22_hub4_reports_pdf.png` |
| 23 | Hub 4: Doctor Connect | Doctor Share Token | `patient/23_hub4_doctor_share.png` |
| 24 | Hub 4: Doctor Connect | Find Care Specialists | `patient/24_hub4_clinic_finder.png` |
| 25 | Hub 5: Community & Hub | Peer Community | `patient/25_hub5_community.png` |
| 26 | Hub 5: Community & Hub | Guides & Articles | `patient/26_hub5_guides.png` |
| 27 | Hub 5: Community & Hub | Community Events | `patient/27_hub5_events.png` |
| 28 | Hub 6: Settings & Privacy | Profile & Preferences (Display Mode + Units + `(i)`) | `patient/28_hub6_profile_settings.png` |
| 29 | Hub 6: Settings & Privacy | Device Settings | `patient/29_hub6_device_settings.png` |
| 30 | Hub 6: Settings & Privacy | Data & Privacy | `patient/30_hub6_data_privacy.png` |
| 31 | Hub 6: Settings & Privacy | About Endo-Twin Nexus | `patient/31_hub6_about.png` |
| 32 | Profile Dialog | Edit Patient Details & Biomarkers Modal | `patient/32_profile_edit_modal.png` |

---

## B. Self-Learning Personal Twin Workstation (`src/personal_twin/self_learning_app.py`) — 2 Screens
| # | View | Reference Blueprint |
|---|---|---|
| 33 | Adaptive Baseline Calibration & Personal vs. Population Comparison | `self_learning/33_self_learning_main.png` |
| 34 | Add / Edit Patient Profile & Calculation Impact Guide (`ft & in`, `(i)`) | `self_learning/34_self_learning_profile_modal.png` |

---

## C. Doctor-Only Clinical Workstation (`desktop/doctor_app/main_enhanced.py` & `ten_minute_wear_diagnostic.py`) — 17 Screens
| # | Sidebar Tab | Subtab | Reference Blueprint |
|---|---|---|---|
| 35 | Dashboard | Clinic Triage & Overview | `doctor/35_doc_dashboard.png` |
| 36 | Patients | Patient Cohort Table (`X/10+` Days, PCOD Status) | `doctor/36_doc_patients.png` |
| 37 | Patient Profile | Overview | `doctor/37_doc_profile_overview.png` |
| 38 | Patient Profile | **10-Day PCOD Timeline** (Flagship) | `doctor/38_doc_profile_10day_pcod_timeline.png` |
| 39 | Patient Profile | PCOD Healing & Complications | `doctor/39_doc_profile_healing.png` |
| 40 | Patient Profile | Lab & Ultrasound | `doctor/40_doc_profile_labs_usg.png` |
| 41 | Patient Profile | Clinical Reports | `doctor/41_doc_profile_reports.png` |
| 42 | Monitoring | Live Multi-Channel Telemetry & SQI | `doctor/42_doc_monitoring.png` |
| 43 | Timeline | Cross-Visit Longitudinal Clinical Timeline | `doctor/43_doc_timeline.png` |
| 44 | Trends | Multi-Week Clinical Trends vs. Cutoffs | `doctor/44_doc_trends.png` |
| 45 | Digital Twin | Hormonal Neural ODE What-If Simulator | `doctor/45_doc_digital_twin.png` |
| 46 | Model Training | Honest Eval Metrics & Accuracy-First Compute | `doctor/46_doc_model_training.png` |
| 47 | Reports | Batch Clinical Reports & FHIR Export | `doctor/47_doc_reports_batch.png` |
| 48 | 10-Min Diagnostic | 10-Minute Stabilized Skin-Contact Diagnostic | `doctor/48_doc_ten_min_diagnostic.png` |
| 49 | Clinical Twins | Side-by-Side Cohort Twin Comparison | `doctor/49_doc_clinical_twins.png` |
| 50 | Device & Hardware | Hardware Diagnostics & Sensor Honesty Log | `doctor/50_doc_device_hardware.png` |
| 51 | Settings | Clinician Units, PCOD Gating & Safety | `doctor/51_doc_settings.png` |

<!-- ENDO-TWIN-V10-SYNC-START -->
---

## V10.0 Live Ecosystem Addendum (Verified Cloud, Mobile, BLE & Gemini Sync)

> **Clinical Honesty Disclaimer:** ENDO-TWIN NEXUS is a **research and risk-screening prototype**. It is **NOT** a medical device, is not clinically validated, and never provides a clinical diagnosis.

| Component | Verified V10.0 Implementation |
| :--- | :--- |
| **Live Showcase & Gemini AI** | `showcase/server.py` (local proxy via `.env`) + `showcase/api/chat.js` (free Vercel serverless `/api/chat` using `gemini-3.5-flash-lite` with automatic offline TF-IDF fallback in `showcase/chatbot_model.js`). |
| **Cloud Sync & Compute Server** | Isolated zero-dependency Python + SQLite server in `cloud_sync_server/app.py` (live on Render at `https://endo-twin-nexus-v10.onrender.com`). Salted PBKDF2-SHA256 auth, strict single-patient isolation, PC self-learned Z-score 5-branch compute, and remote Doctor endpoints. |
| **PC Self-Learning & Doctor Remote** | `src/personal_twin/onboarding.py` (Tab 5: `Cloud Login & Sync`) registers username/password & uploads PC self-learned baselines. `./LAUNCH/DOCTOR_PC.sh` includes **`Open Cloud Remote`** mode (zero USB hardware needed) + embedded `Cloud Patients` tab (`cloud_sync_server/doctor_cloud_widget.py`). |
| **Android V10.0 Patient App** | `android/patient/` (`DIST/android/ENDO_TWIN_NEXUS_Patient_V10.apk`) — Velvet Lavender Dark / Pastel Light Compose UI, all 5 disease branches + SHAP + 28-day ODE simulator, 28-day cycle wheel, symptom logger, FHIR R4 export, Vercel Gemini AI chat, Cloud Sync login, and strict **zero-fake-data** enforcement. |
| **ESP32-S3 40 Hz Real-HR BLE** | `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino` (`ENDO-TWIN-BLE`, 29-byte MTU-negotiated `NexusPacket`, 40 Hz optical PPG, real MAX30102 peak-detected HR/RR with finger-off zeroing, non-blocking DS18B20, 1 Hz env notify; flash with `esp32:esp32:esp32s3:FlashSize=4M,PSRAM=disabled`). |
<!-- ENDO-TWIN-V10-SYNC-END -->
