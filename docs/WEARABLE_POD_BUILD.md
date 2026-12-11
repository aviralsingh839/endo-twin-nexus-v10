# ENDO-TWIN NEXUS — V9 Wearable Build

Use the single current build manual:
`docs/WEARABLE_AND_MEGA_BUILD_MANUAL.md`

## Active controller

**Adafruit Feather ESP32-S3 2MB PSRAM**

## V9 pin map

| Function | Feather pin |
|---|---|
| I2C SDA | GPIO8 |
| I2C SCL | GPIO9 |
| Analog PPG | GPIO4 |
| GSR analog output | GPIO5 |
| DS18B20 DATA | GPIO6 + 4.7k pull-up to 3.3V |
| Status LED | onboard `LED_BUILTIN` |

All I2C modules share SDA/SCL:
- MPU6050: 0x68/0x69
- BME280: 0x76/0x77
- BH1750: 0x23/0x5C

The V9 firmware sends CP3 at 115200 over USB and can also provide Wi-Fi/TCP on port 7777.

**V9 wiring used by this project:** I2C SDA=GPIO8, SCL=GPIO9, analog PPG=GPIO4, GSR=GPIO5, DS18B20=GPIO6. Use this exact map for the current firmware.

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
