# ENDO-TWIN ESP8266 Sensor Pod

## Purpose

The ESP8266 can be used as the low-cost Wi-Fi sensor controller for the ENDO-TWIN research prototype. It is a direct sensor-pod option, not merely a replacement name for the ESP32-S3.

Firmware:

`hardware/esp8266/endo_twin_sensor_pod/endo_twin_sensor_pod.ino`

The pod emits the same newline-delimited **$CP2** data contract already consumed by the desktop and Android network paths.

## Supported prototype sensors

| Sensor | ESP8266 connection | CP2 fields |
|---|---|---|
| MAX30102 | I2C | `ir`, `red` |
| MPU6050 | I2C | `ax..gz` |
| BME280 | I2C | `roomT`, `hum`, `press` |
| DS18B20 | D5 | `temp0` |
| GSR | A0 | `gsr` |

The firmware leaves channels that are not physically connected as explicit placeholders. It does not fabricate ECG, microphone, FSR or light values.

## NodeMCU ESP8266 wiring

### I2C

- D2 / GPIO4 → SDA
- D1 / GPIO5 → SCL
- 3.3 V → sensor VCC where supported
- GND → common ground

MAX30102, MPU6050 and BME280 share the I2C bus.

### DS18B20

- D5 / GPIO14 → DATA
- 3.3 V → VCC
- GND → GND
- Use the normal 4.7 kΩ DATA-to-3.3 V pull-up.

### GSR

- Analog output → A0
- GND → common ground

**Do not feed a voltage above the ESP8266 A0 input limit.** Check the exact NodeMCU board's ADC divider specification before connecting an external analog module.

## Network

The default firmware creates:

- SSID: `ENDO-TWIN-POD`
- Password: `endotwin123`
- IP: `192.168.4.1`
- TCP port: `7777`

The password is a prototype default and must be changed before any non-lab deployment.

The Android/desktop client connects to:

`192.168.4.1:7777`

## Device commands

TCP commands currently supported:

- `PING` → `$ACK,PONG,00`
- `WHOAMI` → `ENDO-TWIN-ESP8266-SENSOR-POD`

## $CP2 contract

The firmware sends one packet approximately every 50 ms:

`$CP2,ms,ir,red,ax,ay,az,gx,gy,gz,temp0,temp1,gsr,micRaw,micRms,micPitch,ecg,fsr,lux,roomT,hum,press,buttons,status,crc`

CRC is the XOR of every character in the payload before the final comma. The existing ENDO-TWIN packet parser validates this CRC.

The ESP8266 pod therefore uses the same downstream path:

`ESP8266 → TCP → CP2 parser → quality control → signal processing → feature extraction → workstation/apps`

## Status flags

The firmware uses the existing status-bit convention where applicable:

- bit 0 — PPG finger absent
- bit 1 — PPG saturated / PPG unavailable
- bit 2 — MPU6050 error
- bit 3 — DS18B20 error
- bit 5 — I2C error
- bit 8 — BME280 error

These flags are engineering/prototype quality indicators, not clinical measurements.

## Build

Install the ESP8266 Arduino core and these libraries:

- ESP8266WiFi
- Adafruit BME280
- OneWire
- DallasTemperature
- SparkFun MAX3010x Sensor Library
- MPU6050 library compatible with `MPU6050.h`

Then select an ESP8266 board such as NodeMCU 1.0 (ESP-12E Module), flash at 115200 baud, and open the serial monitor.

## Bring-up sequence

1. Power the ESP8266 from a stable USB supply.
2. Open serial at 115200.
3. Confirm `ENDO-TWIN ESP8266 SENSOR POD`.
4. Confirm the AP address is `192.168.4.1`.
5. Connect a laptop/phone to `ENDO-TWIN-POD`.
6. Connect a TCP client to port 7777.
7. Confirm `$CP2` lines arrive.
8. Check CRC with the existing ENDO-TWIN parser.
9. Test each sensor independently.
10. Test the complete sensor set.
11. Only after signal quality is acceptable, use the live workstation mode.

## ESP8266 vs ESP32-S3

ESP8266 is now supported as a low-cost prototype pod option.

ESP32-S3 remains useful when the design requires substantially more GPIO, Bluetooth/BLE, local processing or additional peripherals.

The application protocol should remain board-neutral: **device identity may change, but the validated $CP2 contract should not.**

## Research boundary

This is a research/engineering prototype. Sensor readings can be affected by wiring, placement, motion, environmental conditions, ADC limits and sensor quality. The device does not provide a medical diagnosis and does not establish clinical accuracy.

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
