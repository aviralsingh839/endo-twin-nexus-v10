# 03 - Hardware Design - ENDO-TWIN NEXUS ESP32-S3 Cyber-Physical Pod (V8.6.1 / V9.5)

> **Microcontroller:** ESP32-S3 WROOM-1 (240MHz Xtensa Dual-Core, 16MB Flash, 8MB PSRAM)
> **Protocol:** CP3 Serial/BLE with 16-bit CRC Checksum
> **Watchdog:** 1,500ms Disconnection Isoelectric Flatline Safeguard ('Zero Fake Data')
> **Total Bill of Materials (BoM):** Under ₹1,800 INR (~$22 USD)

## Wearable Pod — Adafruit Feather ESP32-S3 V9
- MCU: Adafruit Feather ESP32-S3 2MB PSRAM
- Sensors: analog PPG (A5/GPIO8), MPU6050 (SDA GPIO3/SCL GPIO4), DS18B20 (GPIO6), BME280 (SDA GPIO3/SCL GPIO4), BH1750 (SDA GPIO3/SCL GPIO4), GSR (GPIO5)
- Sampling: 20Hz
- Protocol: $CP3 packet, CRC XOR, fields ir, red, hr, spo2, gsr, ax,ay,az, etc.
- Power: LiPo + charging
- Wiring: See WEARABLE_POD_BUILD.md, HARDWARE_BUILD_GUIDE.md
- Firmware: Arduino sketch, 20Hz loop, $CP2 generation

## Lab Hub (Mega)
- MCU: Arduino Mega 2560
- Sensors: ECG (AD8232), mic (MAX4466), FSR, BME280 (room temp/humidity/pressure), OLED, relay mode
- Purpose: Expanded lab validation, not required for patient app
- See MEGA_HUB_BUILD.md

## Sensor Specifications
- MAX30102: PPG IR+RED, HR bpm, SpO2 %, pulse amplitude, quality - established
- MPU6050: accelerometer + gyroscope, motion index, activity level - established
- DS18B20: skin temp C, room temp C, temp slope - established
- GSR: galvanic skin response, tonic/phasic - established

## Quality Considerations
- PPG quality affected by motion, pressure, skin tone, ambient light
- HRV from PPG less accurate than ECG
- Skin temp not core temp, affected by environment
- GSR affected by sweat, electrode contact

## Failure Handling
- Sensor unavailable: graceful handling, notify, demo mode
- Disconnected: reconnection logic, SerialManager
- Noisy: artifact detection, quality control
- Missing: interpolation not fabrication
- Invalid: validation, discard invalid
- Serial failure: retry, fallback

## Why This Hardware?
Low cost, accessible for Class 11, wrist-worn PPG research common, open-source libraries, reproducible.

## Future Research (Not Implemented Without Dataset)
Cancer, Alzheimer, infectious, kidney, liver, thyroid - marked as future research, no unsupported modules.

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
