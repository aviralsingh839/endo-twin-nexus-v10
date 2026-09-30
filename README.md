# ENDO-TWIN NEXUS — Multimodal AI Digital Hormone Twin

> **Research / Risk-Screening Innovation Prototype**  
> *Not a medical device. Not clinically validated. Does not produce a medical diagnosis.*  
> *Clinical decisions must be made by qualified healthcare professionals.*

---

## 1. Project Overview

**ENDO-TWIN NEXUS** is a local-first physiological modeling and digital twin ecosystem designed for non-invasive PCOS/PCOD risk pre-screening and longitudinal health monitoring.

### Core Philosophy:
$$\text{Sense} \longrightarrow \text{Model} \longrightarrow \text{Predict} \longrightarrow \text{Personalize}$$

* **Sense:** Continuous telemetry from wearable multi-modal sensors (analog PPG, GSR, DS18B20 skin temperature, 6-DoF motion).
* **Model:** Establish patient-specific physiological reference baselines rather than relying solely on arbitrary population averages.
* **Predict / Estimate:** Evaluate incoming observations as deviations ($Z$-scores) relative to the patient's own historical baseline.
* **Personalize:** Online calibration layer (Welford algorithm) continuously adapts baseline parameters while strictly preserving patient data isolation.

---

## 2. System Architecture

```
                    ENDO-TWIN NEXUS PLATFORM ARCHITECTURE

  ┌────────────────────────────────────────────────────────────────────────┐
  │                           WEARABLE SENSORS                             │
  │   ESP32-S3 (Analog PPG GPIO4, GSR GPIO5, DS18B20 GPIO6, MPU6050 I2C)    │
  └───────────────────────────────────┬────────────────────────────────────┘
                                      │ $CP3 CRC Telemetry (USB / Wi-Fi TCP)
                                      ▼
  ┌────────────────────────────────────────────────────────────────────────┐
  │                 STREAMING SIGNAL & FEATURE PROCESSOR                   │
  │    Adaptive Filtering • HRV (RMSSD/SDNN) • IMU Posture • Skin Temp     │
  └───────────────────────────────────┬────────────────────────────────────┘
                                      │
              ┌───────────────────────┴───────────────────────┐
              ▼                                               ▼
  ┌───────────────────────────────┐               ┌───────────────────────────────┐
  │      LOCAL SQLITE & STORE     │               │   DIGITAL TWIN SELF-LEARNER   │
  │   18 Tables • Foreign Keys    │               │  Welford Online Mean & Std    │
  │   Patient Data Isolation      │               │  60s Gated Baseline Capture   │
  └───────────────┬───────────────┘               └───────────────┬───────────────┘
                  │                                               │
                  └───────────────────────┬───────────────────────┘
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
┌───────────────────────────────────┐           ┌───────────────────────────────────┐
│        PATIENT WORKSTATION        │           │        DOCTOR WORKSTATION         │
│  (PySide6 Modern Dark UI • 8 Tabs)│           │ (PySide6 Clinical UI • 10 Tabs)   │
│  Dashboard • Digital Twin • Trends│           │ Roster • Profile • Timeline • Lab │
└───────────────────────────────────┘           └───────────────────────────────────┘
```

---

## 3. Verified Hardware Pinout Table

Wiring matches `hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino`:

| Component / Sensor | Function / Metric | ESP32-S3 Pin | Power | Protocol | Address / Details |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Analog PPG Sensor** | Pulse Waveform & HRV (RMSSD/SDNN) | **GPIO4** | 3.3V | Analog ADC (ADC1_CH3) | Median filtered |
| **GSR / EDA Sensor** | Electrodermal Skin Conductance | **GPIO5** | 3.3V | Analog ADC (ADC1_CH4) | Tonic / Phasic |
| **DS18B20 Temp Sensor** | Precision Skin Temperature | **GPIO6** | 3.3V | 1-Wire Bus | 4.7kΩ pull-up to 3.3V |
| **MPU6050 6-DoF IMU** | 3-axis Accelerometer + Gyroscope | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C | Address `0x68` (or `0x69`) |
| **BME280 Environmental** | Room Temp, Humidity, Pressure | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C (Optional) | Address `0x76` (or `0x77`) |
| **BH1750 Ambient Light** | Ambient Circadian Illuminance | **SDA: GPIO8, SCL: GPIO9** | 3.3V | I2C (Optional) | Address `0x23` (or `0x5C`) |
| **Board Status LED** | Connection & Heartbeat Pulse | **LED_BUILTIN** | Internal | Digital Output | Active telemetry blink |

---

## 4. Quick Start & Running the Platform

Launch the master interactive console:
```bash
./START.sh
```

### Direct Launcher Commands:
* **Patient Workstation:**
  ```bash
  ./START.sh patient
  ```
* **Doctor Workstation:**
  ```bash
  ./START.sh doctor
  ```
* **Self-Learning Personal Model:**
  ```bash
  ./START.sh self-learning
  ```
* **Unified Workstation:**
  ```bash
  ./START.sh unified
  ```
* **Run Automated Tests:**
  ```bash
  ./START.sh test
  # Or directly via pytest:
  pytest
  ```

---

## 5. Workstation Navigation Architecture

### Patient Workstation (8 Navigation Sections):
1. **Dashboard:** Patient ID, baseline status, monitoring status, current measurements, overall trend, recent observations, wearable status, and quick actions.
2. **My Digital Twin:** Conceptual physiological twin explanation, anthropometric profile, learned baseline distribution ($\mu \pm \sigma$), circadian profiles, and confidence indicators.
3. **Monitoring:** Wearable connection manager, modular sensor health checks (with graceful `"Sensor unavailable"` handling for missing sensors), and real-time waveforms.
4. **Timeline:** Longitudinal history with range filter buttons (**1 Day**, **3 Days**, **7 Days**, **30 Days**, **All Time**).
5. **Trends:** Interactive charts for Heart Rate, HRV, Temperature, Activity, and GSR deviation.
6. **Self-Learning:** 6-step personal adaptation pipeline, 60s quality-gated baseline capture with live progress bar, and Welford parameter inspector.
7. **Reports:** Patient summary report generator with medical disclaimer, text export, and **HL7 FHIR R4 Bundle export**.
8. **Settings:** Port configuration, auto-detect USB, switch active participant, and local database backup.

### Doctor Workstation (10 Navigation Sections):
1. **Dashboard:** Clinical summary, patient cards with risk tiers, recent assessments, and quality alerts.
2. **Patients:** Comprehensive patient roster, search & filter, add patient dialog, and selection.
3. **Patient Profile:** Anthropometrics, medical history, clinical follow-up notes, and baseline vs current.
4. **Monitoring:** Deep sensor telemetry inspection and individual channel diagnostics.
5. **Timeline:** Longitudinal chronological events, sessions, and notable physiological shifts.
6. **Trends:** Observed measurements vs patient's own historical baseline (never comparing Patient A vs Patient B).
7. **Digital Twin:** Multi-modal fusion output, chrono-metabolic fingerprint, and follicle morphology analysis.
8. **Reports:** Clinical review report generator with HL7 FHIR R4 Bundle export.
9. **Device:** Hardware diagnostic center, baud rate, packet CRC integrity rate, and I2C scan status.
10. **Settings:** Doctor role verification, system preferences, and audit logs.

---

## 6. Flashing the Wearable Firmware

Ensure Arduino CLI is installed with ESP32 board definitions:
```bash
# Compile and flash to connected ESP32-S3
arduino-cli compile --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
```

---

## 7. Android Native Apps (Kotlin + Compose)

The mobile ecosystem includes native Kotlin + Jetpack Compose + Material 3 applications located in:
* `android/patient` (Patient Mobile Companion)
* `android/doctor` (Doctor Mobile Companion)

### Build Commands:
```bash
./setup_android.sh
./build_apks.sh all
```
Generated debug APKs are placed in `DIST/android/`.

---

## 8. Automated Testing & Quality Assurance

All unit and integration tests are verified and passing cleanly with zero warnings:
```bash
pytest -ra
```
Test suite verifies:
* CP3 packet parser round-trip & CRC integrity
* Patient isolation & zero cross-contamination
* Modular sensor manager & missing-sensor fallback
* HL7 FHIR R4 export & validation
* Global i18n & WHO regional benchmark adjustments
* Personal baseline capture & Welford model adaptation
