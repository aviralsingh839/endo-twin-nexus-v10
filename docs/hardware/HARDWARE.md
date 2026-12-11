# ENDO-TWIN NEXUS — Hardware Architecture

## Active architecture

| Controller | Role | Active |
|---|---|---|
| **Adafruit Feather ESP32-S3 2MB PSRAM** | **Primary wireless wearable** | YES |
| **Arduino Mega 2560** | Bench / lab / expanded controller | YES |
| ESP8266 | Superseded wearable implementation | Legacy |
| ESP32 original wearable | Historical implementation | Legacy |
| Arduino Nano | Historical implementation | Legacy |

## ESP32-S3 wearable

Firmware:
`hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino`

Sensors:
- Analog Pulse Sensor / PPG: **GPIO4 / ADC1**
- GSR/EDA module analog output: **GPIO5 / ADC1**
- DS18B20: **GPIO6**
- MPU6050: I2C on **SDA GPIO8 / SCL GPIO9**
- BME280: I2C on **SDA GPIO3 / SCL GPIO4**
- BH1750: I2C on **SDA GPIO3 / SCL GPIO4**

Expected I2C addresses:
- MPU6050: 0x68 or 0x69
- BME280: 0x76 or 0x77
- BH1750: 0x23 or 0x5C

Transport:
- USB serial 115200
- Wi-Fi SoftAP `ENDO-TWIN-S3`
- password `endotwins3`
- TCP port 7777
- V9 packet: `$CP3,ms,ppg_raw,gsr_raw,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc`

The V9 firmware uses the Feather's native I2C pins instead of generic ESP32 DevKit pins. The single analog PPG channel is used for pulse/HR/HRV research features; conventional SpO2 is not computed from one analog channel.
## Mega hub

Firmware:
`hardware/arduino/endo_twin_mega_lab/endo_twin_mega_lab.ino`

The Mega remains the separate bench/lab controller for expanded experiments.

## Unified build guide

Physical assembly, dimensions, wiring, sensor placement, GSR safety, wearable enclosure and Mega box assembly:

`docs/WEARABLE_AND_MEGA_BUILD_MANUAL.md`

## Safety

Research/educational prototype only. Verify sensor voltage compatibility, battery isolation, body-contact safety, wiring, placement and calibration before testing on a person.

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
