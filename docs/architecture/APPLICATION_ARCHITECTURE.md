# APPLICATION ARCHITECTURE

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Applications

- ENDO-TWIN Desktop: apps/main/main_app.py general dashboard, launcher/main.py Control Center
- Doctor Desktop: desktop/doctor_app/ + launcher/doctor_pc.py, multipatient workstation
- Patient Android: android/patient_app/ Kivy + android/patient/ Native Kotlin Compose
- Doctor Android: android/doctor_app/ Kivy + android/doctor/ Native Kotlin Compose
- Research Lab: apps/research_lab/ + science/
- Diagnostics: launcher/diagnostics.py + scripts/diagnostics/project_health.sh

## Navigation

General: Overview, Measurements, Signals, Personal Baseline, Longitudinal Trends, Sleep & Circadian, Activity, Autonomic Patterns, Metabolic Context, AI & Models, Disease Models → CHRONO-PCOS, Reports, Data & Provenance, Settings

Doctor: Patients, Overview, Measurements, Signals, Timeline, Baseline, Trends, AI/Models, Disease Models, Ultrasound, Reports, Notes, Provenance, Audit, selected patient always visible

Patient: Home, My Health, Measurements, Signals, Baseline, Trends, Timeline, Symptoms, Cycle, AI & Models, CHRONO-PCOS, Reports, Doctor Sharing, Data & Privacy, Settings, patient only own data

## Architecture Pattern

Python: PySide6, scientific core
Kotlin: Jetpack Compose, Material 3, Room, DataStore
Compose UI → ViewModel → Use Case → Repository → Data Source

Local-first, offline-first, no cloud.

See docs/benchmarks/REFERENCE_REPOSITORY_AUDIT.md for reference patterns from nowinandroid, heartwood, health-companion.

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
