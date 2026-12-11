# ENDO-TWIN NEXUS V9 — Desktop Wearable

## Primary wearable

ESP32-S3 + low-cost analog Pulse Sensor + GSR + MPU6050.

### Pin map

| Function | ESP32-S3 pin |
|---|---:|
| Analog Pulse Sensor output | GPIO4 |
| GSR analog output | GPIO34 |
| I²C SDA | GPIO21 |
| I²C SCL | GPIO22 |
| Status LED | GPIO2 |

I²C devices are optional:
- MPU6050 at 0x68/0x69
- BME280 at 0x76/0x77
- BH1750 at 0x23/0x5C

The analog Pulse Sensor is a single-channel PPG source. The workstation derives pulse rate and quality-gated pulse-variability features; it does not claim SpO₂ from this channel.

## Packet protocol

USB Serial and Wi-Fi TCP 7777 use the same CP3 frame:

`$CP3,ms,ppg_raw,gsr_raw,ax,ay,az,gx,gy,gz,roomT,hum,press,lux,status,crc`

CRC is the XOR of every character in the payload before the final comma.

## Raw-data calibration

The desktop performs a separate calibration layer so acquisition values remain auditable.

**Offset calibration**
- accelerometer X/Y bias
- accelerometer Z resting-gravity error
- gyroscope X/Y/Z zero offsets

**Baseline-relative calibration**
- analog PPG
- GSR

**Reference capture without silent unit changes**
- BME280 temperature / humidity / pressure
- BH1750 lux

The calibration page shows channel readiness, baseline/scale estimates and calibration status. A manual reset is available from the Patient Workspace.

This is engineering calibration, not traceable metrology or clinical calibration.

## Desktop workflow

1. Start the desktop workstation.
2. Choose DEMO, USB sensor mode, or ESP32 Wi-Fi mode.
3. Wear the pod with stable finger contact on the Pulse Sensor and GSR electrodes.
4. Keep the pod still for the first few seconds so IMU offsets can stabilize.
5. The workstation streams the calibrated analog waveform and updates signal quality.
6. Patient context and longitudinal data remain separate from the raw sensor layer.

## PCOS / PMOS complication context

The new **PCOS / PMOS Complication Context** workspace separates:
- measured/entered metabolic context
- blood-pressure context
- lipid-data gaps
- menstrual/endometrial context
- sleep/autonomic wearable context
- androgenic/dermatologic clinical-data gaps
- wellbeing/validated-screening data gaps

The page is intentionally a context/surveillance surface. It does not convert wearable readings into a diagnostic probability and does not replace clinical assessment.

## Architecture note

The workstation now avoids the previous duplicate-sample path: the Session owns streaming feature extraction, while the UI consumes its emitted sample/feature signals.

Android application code is not part of this wearable-focused implementation.


## V9.1 Front-End Dashboard + PCOD Progress

The Doctor and Patient workstations now use the reference-inspired dark navy / blue-violet UI language and include patient-state cards, live signal presentation, quick actions and a combined PCOD Healing & Complications workspace.

The Self-Learning Model is an explicit START menu option. It collects patient name/details and patient-reported PCOD/PCOS status, captures a person-specific baseline from live wearable data, and stores the result per participant ID. Demo data cannot become a baseline.

The PCOD progress table is a presentation of the existing LongitudinalEngine classifications (normal, single, persistent, progressive, recovery, insufficient and missing). The UI uses those results to describe movement toward the personal baseline; it does not introduce a second disease or healing algorithm.

The complication table is gated by the patient-reported PCOD/PCOS status. When the status is No or Unknown, the existing PCOSComplicationContextEngine is not evaluated and the table remains disabled. When the status is Yes, the existing engine output is displayed as research context and data-needed rows.

See docs/UI_V9_FRONTEND.md for the cross-workstation data flow, UI behavior and backup branch reference.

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
