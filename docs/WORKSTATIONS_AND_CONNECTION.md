# ENDO-TWIN NEXUS V8.7 — Workstations & Connection

## Active hardware paths

**ESP8266 primary wearable**
→ USB Serial or Wi-Fi/TCP
→ CP2
→ Patient / Doctor / Research processing

**Arduino Mega bench/lab**
→ USB Serial
→ CP2
→ Prototype / Research processing

The workstation accepts dynamically discovered serial ports; it does not assume `/dev/ttyUSB0`.

## Modes

- DEMO MODE: deterministic synthetic stream explicitly labelled `DEMO_DATA`
- LIVE SENSOR MODE: actual CP2 packets from ESP8266 or Mega, CRC checked before processing

## Android

Native Kotlin + Jetpack Compose + Material 3 remain the Android architecture. ESP8266 has no BLE, so mobile live acquisition uses Wi-Fi/TCP. The default AP is `ENDO-TWIN-ESP8266` with TCP port 7777.

## Local-first data

Patient data, doctor data, raw sensor data and research outputs remain locally scoped with provenance. Missing evidence produces UNKNOWN / insufficient-evidence states rather than invented values.

## Prototype Lab

Doctor → Prototype Lab is the engineering surface for testing ESP8266 and Mega hardware before using a session in the wider ENDO-TWIN pipeline.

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
