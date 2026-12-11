# Synthetic Longitudinal Scenarios - CHRONO-TWIN NEXUS V8.3

All data in this folder is SYNTHETIC - clearly labelled.
Never presented as real clinical data.

## Scenarios

### scenario_1_stable
- Type: stable
- Expected: LOW CHANGE SIGNAL
- Description: Physiology stays within normal personal variation.

### scenario_2_gradual
- Type: gradual
- Expected: EARLY CHANGE SIGNAL
- Description: A parameter slowly moves away from baseline.

### scenario_3_persistent
- Type: persistent
- Expected: PERSISTENT MULTIMODAL SIGNAL
- Description: Multiple related signals remain abnormal for extended period.

### scenario_4_temporary
- Type: temporary
- Expected: TEMPORARY EVENT, not disease signal
- Description: Signals change briefly and return to baseline.

### scenario_5_sensor_failure
- Type: sensor_failure
- Expected: LOW SENSOR CONFIDENCE
- Description: One sensor stops producing valid data. Must not be interpreted as physiological abnormality.

### scenario_6_recovery
- Type: recovery
- Expected: RECOVERY TREND
- Description: Previously abnormal pattern gradually returns toward baseline.

## Usage

Each file contains 60 days of 24 samples/day with realistic:
- individual baselines
- circadian modulation
- sensor noise, missing data, motion artifacts
- scenario-specific deviations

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
