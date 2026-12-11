# ENDO-TWIN V8.6 — Doctor Desktop

Launch:
```bash
./START.sh doctor
```

Startup mode is chosen before the workstation opens:
**DEMO MODE** or **LIVE SENSOR MODE**.

Doctor surface:
**Command Center · Patient Registry · Live Signals · CHRONO-PCOS · Ultrasound · Reports · Mobile Link**

DEMO MODE contains named synthetic review cases. The registry can filter by condition/module and sort by research priority, research risk or condition. Tier, risk and drivers are clearly labelled synthetic UI data.

LIVE SENSOR MODE uses CRC-checked Arduino packets and the existing PPG/HRV/IMU/GSR/temperature processing chain. Live patient records are not given fabricated disease risk.

Doctor mobile bridge: **7777**.


## Patient creation + Prototype Lab

The Doctor Workstation now supports **+ Add Patient** from the Patients screen. A local patient record can be created with an optional display name, anonymous ID, age and BMI. Missing fields remain absent/UNKNOWN; creating a patient does not automatically run a disease model.

The sidebar also includes **Prototype Lab**. In LIVE SENSOR MODE it observes the same CRC-checked Arduino stream used by the workstation and shows:
- packet count and observed packet rate;
- PPG/HR quality state;
- IMU motion/activity;
- DS18B20 temperature;
- GSR status;
- AD8232 lead-off/raw state;
- FSR, microphone and environment channel status when present;
- firmware status flags;
- a 15-second engineering acceptance test;
- exportable test report.

A module marked PASS means the software received/processsed data during the engineering test. It does not establish sensor calibration, medical accuracy or clinical validity.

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
