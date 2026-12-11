# 02 - System Architecture - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

> **Architecture Paradigm:** Sense → Model → Predict → Personalize
> **Core Compute:** ESP32-S3 (240MHz) Wearable Pod + Offline Python/PySide6 Edge Engine + Local SQLite (Zero Cloud)

## Overview
Preserves ALL V8.3 functionality, adds modular layers.

## Layers
1. Hardware: Nano pod (MAX30102, MPU6050, DS18B20, GSR), Mega hub (ECG, mic, FSR, BME280, OLED)
2. Serial: $CP2 packet CRC XOR 20Hz, PacketParser, SerialManager, reconnection
3. Signal Processing: Filtering, BaselineRemoval, ArtifactDetection, QualityControl
4. Feature Extraction: RealtimeFeatureExtractor HR, HRV RMSSD/SDNN/pNN50, GSR tonic/phasic, motion, temp
5. Baseline Calibration: Personal baseline, longitudinal
6. Disease Modules: PCOS, Sleep, Cardiometabolic, Autonomic - risk signals only
7. Fusion: MultimodalFusion
8. Chrono-Metabolic: circadian, autonomic, variability, activity, temp, metabolic, longitudinal - distinguishes established/derived/experimental/ML/clinical
9. Screening Results: research / risk-screening — not diagnosis
10. Reporting: professional reports with disclaimer
11. Local Data Layer: SQLite 18 tables, LocalDatabase, auth, CRUD, access control, export/import, backup, audit
12. Data/Sync Layer: Controlled export/import/backup/restore/encrypted package, deliberate sharing not automatic
13. Application Layer: Patient Android, Doctor Android, Doctor PC (preserves src/ui/main_window.py), Provider Network, Website

## Data Flow
Sensors → Serial → Signal Processing → Features → Baseline → Modules → Fusion → Fingerprint → Screening → Report → DB → Apps

## Preservation
- src/core/* preserved
- src/disease_modules/* preserved
- src/fusion/*, explainability/*, signal_processing/*, serial_io/*, utils/*, ui/main_window.py, config, data_models preserved

## New Modular Core
core/signal_processing wrappers src/signal_processing
core/sensors wrappers serial_io
core/features wrappers feature_extraction
core/analysis wrappers disease_modules, fusion, chrono-metabolic
core/ai wrappers training, evaluation
core/ultrasound preserves ultrasound pipeline
core/chrono_metabolic new fingerprint engine with provenance

## Offline-First
Core works without internet: patient records, sensor collection, signal processing, AI inference, ultrasound, reports, historical, local DB
Internet optional: provider directory, map tiles, updates, controlled sync

## Security
Local auth, role separation PATIENT/DOCTOR/ADMIN, encrypted storage prototype Fernet, controlled export, audit logging, minimal collection, no cloud upload, patient cannot access other patient, doctor only authorized.

## Performance
Ordinary hardware, avoid heavy cloud/APIs/proprietary/unnecessary frameworks. Prefer Python, PySide6, PyQtGraph, NumPy, Pandas, PySerial. Do NOT introduce Dash/Plotly/Flask/Electron unless architectural reason not replacing existing. Android Kivy offline SQLite APK via Buildozer.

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
