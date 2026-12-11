# ENDO-TWIN NEXUS — Current Wiring

The complete physical construction, enclosure dimensions, sensor placement, GSR finger-electrode assembly, and Mega hub assembly are documented in:

**docs/WEARABLE_AND_MEGA_BUILD_MANUAL.md**

## ESP32-S3 primary wearable (Adafruit Feather ESP32-S3 2MB PSRAM)

The V9 wearable now uses the board's labeled SDA/SCL pins. On this Feather these are GPIO3/GPIO4. GPIO8 is the board's A5/ADC1 pin and is used for analog PPG; GPIO5 (D5) is used for GSR; GPIO6 (D6) is used for DS18B20.

| Module | Signal | Feather pin |
|---|---|---|
| MPU6050 | SDA | **SDA / GPIO8** |
| MPU6050 | SCL | **SCL / GPIO9** |
| BME280 | SDA | **SDA / GPIO8** |
| BME280 | SCL | **SCL / GPIO9** |
| BH1750 | SDA | **SDA / GPIO8** |
| BH1750 | SCL | **SCL / GPIO9** |
| Analog Pulse Sensor | AO | **GPIO4 / ADC1** |
| GSR module | AO | **GPIO5 / ADC1** |
| DS18B20 | DATA | **GPIO6** |
| Status LED | onboard | `LED_BUILTIN` |

I2C power is supplied through the Feather's I2C power circuit; the V9 firmware explicitly enables `PIN_I2C_POWER` when the board core exposes it.

Expected digital addresses:
- MPU6050: 0x68 or 0x69
- BME280: 0x76 or 0x77
- BH1750: 0x23 or 0x5C
- MAX17048/LC709203 battery monitor: board-dependent 0x36 or 0x0B

The V9 transport is USB serial at 115200 and Wi-Fi SoftAP `ENDO-TWIN-S3` on TCP port 7777. The wire packet is `$CP3`.
## GSR finger electrodes

The electrodes connect to the **GSR module**, not directly to the ESP32 GPIO. The GSR module analog output goes to **D5 / GPIO5 (ADC1)**.

Recommended prototype: index-finger electrode + middle-finger electrode, with approximately 20–30 mm center-to-center spacing when the fingers are relaxed.

Use a battery-powered isolated setup for body-contact testing and follow the GSR module's electrical limits.

## Arduino Mega 2560 lab controller

| Module | Mega connection |
|---|---|
| I2C | SDA D20, SCL D21 |
| DS18B20 | D2 |
| GSR | A0 |
| MAX4466 | A1 |
| AD8232 OUT | A2 |
| FSR | A3 |
| ECG LO+ / LO− | D11 / D12 |
| Buttons | D3/D4/D5 |
| LEDs | D8/D9/D10 |
| Buzzer | D6 |

For the complete enclosure/box assembly, use the unified manual above.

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
