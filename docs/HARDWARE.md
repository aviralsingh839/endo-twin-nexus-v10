# ENDO-TWIN NEXUS — Hardware Architecture & Wiring Guide

## 1. Overview
ENDO-TWIN NEXUS connects with an **Adafruit Feather ESP32-S3 (2MB PSRAM)** wearable sensor pod and optional **Arduino Mega 2560** lab hub.

The primary transport is the **$CP3** frame stream (USB CDC Serial at 115200 baud or Wi-Fi SoftAP TCP at port 7777).

---

## 2. Verified Hardware Wiring & Pinout Table

All pin assignments are extracted directly from `hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino`:

| Component / Sensor | Function / Metric | ESP32-S3 Pin | Power | Protocol | Address / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Analog PPG Sensor** | Photoplethysmography (Pulse, HRV) | **GPIO4** | 3.3V | Analog ADC (ADC1_CH3) | Median-filtered 5-sample ADC |
| **GSR / EDA Sensor** | Electrodermal Activity (Skin conductance) | **GPIO5** | 3.3V | Analog ADC (ADC1_CH4) | Finger electrodes (Tonic/Phasic) |
| **DS18B20 Temp Sensor** | Precision Skin Temperature | **GPIO6** | 3.3V | 1-Wire Bus | 4.7kΩ pull-up to 3.3V |
| **MPU6050 6-DoF IMU** | 3-axis Accelerometer + Gyroscope | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C | Address `0x68` (or `0x69`) |
| **BME280 Environmental** | Room Temp, Humidity, Barometric Pressure | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C (Optional) | Address `0x76` (or `0x77`) |
| **BH1750 Ambient Light** | Circadian Ambient Illuminance | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C (Optional) | Address `0x23` (or `0x5C`) |
| **Board Status LED** | Connection & Heartbeat Pulse | **LED_BUILTIN** | Internal | Digital Output | Blinks on telemetry stream |

---

## 3. Communication Protocol ($CP3 Frame Format)

The ESP32-S3 emits 20Hz frames with an 8-bit XOR checksum:

```text
$CP3,ms,ppg_raw,gsr_raw,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc
```

### Frame Fields:
0. `$CP3`: Header identifying analog wearable protocol
1. `ms`: Timestamp in milliseconds since boot
2. `ppg_raw`: Analog PPG ADC reading (0–4095)
3. `gsr_raw`: Analog GSR ADC reading (0–4095)
4. `ax`: Accelerometer X axis (g)
5. `ay`: Accelerometer Y axis (g)
6. `az`: Accelerometer Z axis (g)
7. `gx`: Gyroscope X axis (°/s)
8. `gy`: Gyroscope Y axis (°/s)
9. `gz`: Gyroscope Z axis (°/s)
10. `skinT`: DS18B20 skin temperature in °C
11. `roomT`: BME280 room temperature in °C (NaN if not connected)
12. `hum`: BME280 relative humidity in % (NaN if not connected)
13. `press`: BME280 atmospheric pressure in hPa (NaN if not connected)
14. `lux`: BH1750 illuminance in Lux (NaN if not connected)
15. `status`: 16-bit bitfield of sensor diagnostics
16. `crc`: 2-digit Hexadecimal XOR checksum of all characters preceding `,crc`

### Diagnostic Status Bits:
* Bit 0 (`ST_PPG_LOW`): PPG signal amplitude low
* Bit 1 (`ST_PPG_SAT`): PPG ADC saturated
* Bit 2 (`ST_MPU_ERR`): MPU6050 I2C bus not responding (`0x68 not found`)
* Bit 3 (`ST_TEMP_ERR`): DS18B20 1-Wire communication error
* Bit 4 (`ST_GSR_SAT`): GSR electrodes open or saturated
* Bit 5 (`ST_I2C_ERR`): I2C bus lockup or transmission error
* Bit 8 (`ST_BME_ERR`): Optional BME280 not found
* Bit 9 (`ST_LIGHT_ERR`): Optional BH1750 not found

---

## 4. Firmware Flashing Instructions

### Prerequisites
Install Arduino CLI or Arduino IDE with ESP32 board definitions:
```bash
# Using Arduino CLI
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit MPU6050" "OneWire" "DallasTemperature" "BH1750" "Adafruit BME280 Library"
```

### Compiling and Uploading
```bash
# Compile and flash to connected ESP32-S3
arduino-cli compile --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
```

---

## 5. Graceful Missing-Sensor Behavior
* **MPU6050 Missing:** Workstation flags `Status: Not detected (I2C 0x68 not found)`. Activity and motion index are gated out; PPG pulse analysis continues unaffected.
* **GSR Missing:** GSR calculations are disabled gracefully.
* **BME280 / BH1750 Missing:** Environmental indicators display `Not connected`.
* **Zero-Crash Rule:** If any physical sensor disconnects or encounters an electrical fault, the workstation handles the error safely and continues processing remaining signals.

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
