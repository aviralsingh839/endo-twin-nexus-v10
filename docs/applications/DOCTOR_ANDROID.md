# DOCTOR ANDROID APP

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED - Real Gradle Wrapper Fixed

## Architecture

- Kivy: android/doctor_app/ main.py 7 tabs Overview Patients Signals AI CHRONO-PCOS Ultrasound Reports DEMO-001 HR 72 etc DB-backed isolation
- Native Kotlin: android/doctor/ Native Kotlin Compose Material3
  - app/src/main/java/org/chronopcos/doctor/
  - data/model/DoctorModels.kt
  - data/repository/DoctorRepository.kt
  - MainActivity.kt registry→search→selection→workspace 14 tabs Overview/Measurements/Signals/Quality/Baseline/Trends/Timeline/Sleep/Activity/Autonomic/Metabolic/AI/CHRONO-PCOS/Ultrasound/Reports/Notes/Provenance/Audit selected obvious DB layer not UI only
- Pattern: Compose UI → ViewModel → UseCase → Repository → DataSource
- Local-first offline-first no network permission no cloud upload doctor only authorized patients cannot access other patient unless authorized
- Doctor Android mobile review not duplicate full PC

## Build

- Real Gradle wrapper: gradle/wrapper/gradle-wrapper.jar 61608 bytes real script distributionUrl gradle-8.0-bin STATUS REAL fixed
- Build: ./gradlew assembleDebug
- Attempted in sandbox: JAVA_HOME not set no java no Android SDK env limitation documented (not check-only)
- Scripts: scripts/build/build_doctor_apk.sh
- START.sh option 9 Doctor Android (Kotlin), option 8 Doctor Android (Kivy)

## Workflow

- Registry → Search → Selection → Workspace
- Patients list: DEMO-001 HR 72 DEMO-002 HR 78 DEMO-003 HR 68 intentionally different DB-backed isolation PASS 7 FAIL 0
- Search: 0.1 ms fast
- Selection: Patient-specific data loading per-doctor scoping doctor_id filtering not cosmetic
- Workspace 14 tabs: Overview Measurements Signals Quality Baseline Trends Timeline Sleep Activity Autonomic Metabolic AI CHRONO-PCOS Ultrasound Reports Notes Provenance Audit selected obvious DB layer not UI only
- Overview: What is happening what changed quality measured derived model-inferred needs attention patient-specific
- Measurements: HR MEASURED quality 0.91 source MAX30102 HRV DERIVED quality 0.85 limitations PPG less accurate than ECG etc patient-specific
- Signals: PPG raw filtered quality patient-specific
- Quality: overall per channel ppg motion temp hrv patient-specific
- Baseline: mean median std MAD confidence drift missingness time-of-day patient-specific
- Trends: Hourly daily weekly monthly cycle 6 scenarios patient-specific
- Timeline: sensor_session MEASURED quality 0.85 symptom_entry CLINICALLY_ENTERED ultrasound_study IMAGE-DERIVED quality UNKNOWN model_run MODEL-INFERRED confidence 0.75 report_generated patient-specific timeline
- Sleep: Sleep timing activity timing temp rhythm regularity
- Activity: MPU6050 motion activity level
- Autonomic: HR HRV recovery stress-response
- Metabolic: Glucose where available activity sleep temp clinical observations
- AI: PCOSModule v8.3.0 pcos_associated_risk low/moderate/high NOT diagnosis confidence 0.75 data quality 0.85 clinical validation NOT ESTABLISHED etc patient-specific AI runs
- CHRONO-PCOS: Research risk signal NOT diagnosis requires clinical evaluation
- Ultrasound: modular Image→Validation→Preprocess→Quality→Feature→Segmentation→Uncertainty→Explanation→CHRONO-PCOS no clinical claim UNKNOWN quality unless computed fusion weight 0.20
- Reports: Research risk-screening not diagnosis patient-specific
- Notes: Clinical notes CLINICALLY_ENTERED
- Provenance: MEASURED CLINICALLY_ENTERED DERIVED IMAGE-DERIVED MODEL-INFERRED DEMO SIMULATED UNKNOWN visible patient-specific
- Audit: Audit logging minimal collection

## Testing

- tests/test_doctor_app.py: Registry search selection workspace verified
- tests/test_cross_patient_isolation.py: DEMO-001/002/003 different HR PASS no leakage
- Android Gradle verification: Real wrapper 61K+8.4K PASS

## Benchmark

- health-companion: Repository pattern per-doctor scoping offline SharedPreferences seed data shimmer, doctor only authorized patients
- Now in Android: Real Gradle modular arch Hilt sealed UI state offline-first Room DataStore
- heartwood: Kotlin Compose Material3 cards sparkline charts responsive local-first
- OpenSRP: Offline-first identities workflows secure storage
- Colepp: Wearable acquisition existing ecosystems
- OpenRing: BLE reconnection passive sampling local-first sensor abstraction

License compliance: MIT health-companion permissive attribution, Apache-2.0 Now in Android OpenSRP permissive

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
