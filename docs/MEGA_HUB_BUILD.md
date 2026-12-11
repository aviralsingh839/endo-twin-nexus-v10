# MEGA HUB BUILD - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Expanded Laboratory / Base Station

Preserved from V8.1 as expanded experimental sensors hub in V8.3.

### Components

- Arduino Mega 2560
- Pod sensors: MAX30102, MPU6050, DS18B20, GSR
- Plus:
  - ECG AD8232 (A1, LO- D30, LO+ D31)
  - Microphone MAX4466 (A2, RMS + pitch)
  - FSR pressure sensor (A3, finger pressure correction)
  - Light sensor BH1750 I2C or LDR A4
  - BME280 environment (I2C SDA 20 SCL 21, room temp, humidity, pressure)
  - OLED 128x64 I2C 0x3C
  - LEDs, buzzer, buttons D22-33
- Power: 5V 2A bench supply

### Wiring

See legacy `chrono_pcos_project V8/docs/ARDUINO_WIRING_GUIDE.md` for full details - preserved.

### Firmware

`hardware/arduino/chrono_pcos_mega_firmware/chrono_pcos_mega_firmware.ino`

- Same packet format $CP2 but with extra channels filled
- Periodic ECG checkpoints
- OLED shows live vitals
- Relay mode: if RELAY_POD_SERIAL1=1, forwards every pod line from Serial1 to USB, so dashboard connects to Mega only

### Testing

- Same as pod plus ECG: connect leads, check ecg_raw, ecg_quality >0.55 uses ECG for HR/HRV instead of PPG
- FSR: press, check fsr_pressure_index, extreme pressure degrades PPG quality
- Mic: check mic_rms, mic_pitch, voice_vasc_score
- BME280: room temp, humidity, pressure

### V8.3 Architecture

```
WEARABLE POD → physiological data (primary)
MEGA HUB → expanded experimental sensors (lab)
PC → CHRONO-TWIN NEXUS ENGINE
```

- Software gracefully operates with missing sensors
- Mega hub not required for core functionality
- Pod alone sufficient for all 4 disease modules (PCOS, Sleep, Cardiometabolic, Autonomic)

### When to Use Mega Hub

- Lab experiments with ECG validation
- FSR pressure correction study
- Environment context (room temp, humidity)
- OLED standalone display
- Relay for pod when PC far

### Preservation

V8.1 Mega hub still works in V8.3, no breaking changes to packet protocol.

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
