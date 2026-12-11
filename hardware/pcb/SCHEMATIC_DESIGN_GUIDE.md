# ENDO-TWIN NEXUS — Wearable PCB Hardware Design & Production Guide

> **V9.5 Hardware Specification: Ultra-Compact Biometric Wearable**  
> *Form Factor: Screenless Pod (34 mm × 26 mm × 6.5 mm) | Inspired by Whoop 4.0 & Ultrahuman*  
> *Target Unit BOM Cost: < $9.00 USD (< ₹750 INR)*

---

## 1. Design Philosophy: Inspired by Whoop 4.0 & Ultrahuman

To maximize **clinical measurement accuracy**, **portability**, and **comfort**, this PCB abandons bulky generic devboards and adopts the **Double-Sided Biometric Isolation Architecture** used by high-end clinical wearables:

```
                     CROSS-SECTION OF WEARABLE POD
 ═══════════════════════════════════════════════════════════════════════
   ▲  TOP SHELL (Facing Room / Environment)
   │  • Micro Gore-Tex Barometric & Humidity Air Vent (for BME280)
   │  • Clear Translucent Light Pipe (for BH1750 Circadian Lux)
   │  • Bi-Color Status LED (Charging & BLE Pairing)
 ───────────────────────────────────────────────────────────────────────
   ▲  TOP PCB LAYER (Digital Core & Power)
   │  • ESP32-S3-MINI-1 (Dual-Core 240MHz, BLE 5.0, 8MB Flash)
   │  • TP4056 Linear Li-Ion Charger + ME6211 3.3V & 1.8V Low-Noise LDOs
   │  • MPU6050 6-Axis IMU (Motion, Steps, Sleep Actigraphy, I2C 0x68)
   │  • BME280 Environmental Sensor (Room Temp, Humidity, Pressure, I2C 0x76)
   │  • BH1750 Digital Light Sensor (Photoperiod Lux, I2C 0x23)
   │  • 16-Pin USB-C Receptacle (TYPE-C-31-M-12, C165948: D+/D- + 5.1k CC1/CC2)
 ───────────────────────────────────────────────────────────────────────
   ▼  PCB SUBSTRATE: 1.0 mm 4-Layer FR-4 with 1.2 mm Routed Thermal Moat
 ───────────────────────────────────────────────────────────────────────
   ▼  BOTTOM PCB LAYER (Skin-Contact Physiological Sensors)
   │  • MAX30102EFD+T Digital Optical PPG & Pulse Oximeter (I2C 0x57, Red+IR)
   │  • Integrated Optical Window + Silicone Light-Exclusion Ring
   │  • 2× Concentric ENIG Gold-Plated Dry Electrodes (Optional GSR, GPIO5)
   │  • Thermally Moated DS18B20 Peninsula (1.2 mm 3-Sided Cutout) or J3 Flex-Tail
 ═══════════════════════════════════════════════════════════════════════
   ▼  HUMAN SKIN (Wrist / Bicep Capillary Bed)
```

---

## 2. Key Engineering Secrets for High Accuracy

### A. Integrated Digital Optical PPG — MAX30102 (Reconciled with Firmware)
* **Firmware Parity:** Both `endo_twin_wearable.ino` and `endo_twin_wearable_ble.ino` read the **MAX30102** (`U9`, LCSC `C181449`) over the shared I2C bus (`GPIO8` SDA / `GPIO9` SCL, address `0x57`) with optional interrupt on `GPIO4`.
* **Power Integrity:** A dedicated `1.8V` LDO (`ME6211C18M5G`, `U10`) powers `MAX30102 VDD` while `VLED+` runs on `3.3V`, providing clean 18-bit Red + IR PPG waveforms with integrated ambient-light cancellation and finger-off detection.

### B. DS18B20 Thermal Moat & Polyimide Flex-Tail Isolation
* **The Problem:** Mounting a `DS18B20` on the same continuous copper plane as the ESP32-S3 MCU and TP4056 battery charger causes self-heating conduction (+1.5 °C to +3.0 °C bias) that corrupts basal skin temperature tracking.
* **The Solution:** Place `U3` (`DS18B20Z+`) and its `6 mm × 6 mm` ENIG skin thermal slug (`PAD3`) on a **thermally isolated PCB peninsula surrounded on 3 sides by a 1.2 mm routed air-gap thermal moat** (with zero copper ground/power plane bridging the moat — only narrow `0.15 mm` traces for `1-Wire`, `3V3`, and `GND`), OR attach an external **3-pin 0.5 mm FPC polyimide flex-tail (`J3`, LCSC `C2856795`)** so the skin probe sits completely off the main board.

### C. Native USB-C Flashing & 5V Negotiation (16-Pin Receptacle)
* **Why 16-Pin (Not 6-Pin):** A 6-pin USB-C connector (`C2835408`) lacks `D+`/`D-` pins and cannot flash the ESP32-S3. This BOM uses the **16-pin `TYPE-C-31-M-12` (`C165948`)** wiring `A6/B6` (`USB_D+` → `GPIO20`), `A7/B7` (`USB_D-` → `GPIO19`), and two **`5.1 kΩ` pull-down resistors (`R13`, `R14`, `C25905`)** on `CC1`/`CC2` for standards-compliant USB-C 5V UFP negotiation.

---

## 3. Microcomputer & Sensor Selection (BOM Cost Optimization)

By selecting SMD components available in the **JLCPCB Basic & Preferred Parts Library**, complete machine assembly is achieved at minimum cost:

| Component | Part Description | Footprint | Approx. Cost |
| :--- | :--- | :--- | :--- |
| **Microcomputer** | **ESP32-S3-MINI-1-N8** (240MHz, BLE 5.0, 8MB Flash) | 13.2 × 16.6 mm | **$2.15** (₹180) |
| **Optical PPG** | **MAX30102EFD+T** (I2C 0x57 Red+IR PPG) + **ME6211 1.8V LDO** | OESIP-14 / SOT-23-5 | **$2.18** (₹182) |
| **GSR / EDA (Opt.)** | Dual ENIG Gold Pads + **LMV358IDR** Conditioning Op-Amp | Integrated + SOIC-8 | **$0.12** (₹10) |
| **Skin Temperature** | Maxim Dallas **DS18B20Z+** (Thermal Moat + J3 FPC Flex-Tail) | SOIC-8 / FPC-3P | **$0.67** (₹56) |
| **6-Axis Motion IMU** | InvenSense **MPU-6050** (3-axis Accel + 3-axis Gyro, 0x68) | QFN-24 (4×4 mm) | **$0.85** (₹70) |
| **Environmental** | Bosch **BME280** (Temp, Humidity, Pressure, 0x76) | LGA-8 (2.5×2.5 mm) | **$1.65** (₹138) |
| **Ambient Light** | Rohm **BH1750FVI-TR** (16-bit Circadian Lux, 0x23) | WSOF6 (1.6×1.6 mm) | **$0.42** (₹35) |
| **Power Management** | **TP4056** LiPo Charger + **ME6211** 3.3V Low-Dropout LDO | ESOP-8 / SOT-23-5 | **$0.22** (₹18) |
| **USB-C & Passives** | **16-Pin TYPE-C-31-M-12 (C165948)**, 5.1k CC1/CC2, Caps, JST-SH | 0402 / 0603 SMD | **$0.92** (₹76) |
| **Total Estimated Component BOM** | | | **~$9.18 USD (₹765 INR)** |

*Five fully assembled boards on JLCPCB typically cost **~$45 – $55 total** including PCB fabrication and SMT pick-and-place assembly!*

---

## 4. Schematic Netlist & Pin Connections

The PCB wiring matches both verified ESP32-S3 firmwares (`hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino` and `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino`):

```
                        ESP32-S3-MINI-1 PINOUT MAPPING
                       ┌───────────────────────────────┐
                       │        ESP32-S3-MINI-1        │
                       │                               │
 (MAX30102 INT Opt.)   │ GPIO4                         │
 (GSR Filtered Analog) │ GPIO5 (ADC1_CH4, optional)    │
 (DS18B20 1-Wire Bus)  │ GPIO6 (4.7kΩ pull-up, moated) │
 (Shared I2C Data)     │ GPIO8 (SDA) ──────────────────┼──► MAX30102 (0x57)
 (Shared I2C Clock)    │ GPIO9 (SCL) ──────────────────┼──► MPU6050  (0x68)
 (Status Blue/Red LED) │ GPIO10                        │  ├──► BME280   (0x76)
 (USB-C 16P Data -)    │ GPIO19 (USB_D- → J1 A7/B7)    │  └──► BH1750   (0x23)
 (USB-C 16P Data +)    │ GPIO20 (USB_D+ → J1 A6/B6)    │
                       │ 3V3 (ME6211C33) / 1V8 (U10)   │
                       │ GND (Ground Plane + Moat)     │
                       └───────────────────────────────┘
```

---

## 5. 4-Layer PCB Stackup Specifications

For optimal noise immunity between analog bio-signals (GSR), optical I2C (MAX30102), and digital high-speed signals (ESP32-S3 240MHz clock & 2.4GHz BLE RF), use a **4-Layer JLC2313 / standard stackup (1.0 mm thickness)**:

1. **Layer 1 (Top Signal & Components):** ESP32-S3 module, power circuits, 16-pin USB-C (`J1`), BME280, BH1750, MPU6050.
2. **Layer 2 (Internal Solid Ground Plane):** Unbroken copper GND plane shielding sensitive circuits — **excluded across the 1.2 mm DS18B20 thermal moat**.
3. **Layer 3 (Power & Slow Digital):** 3.3V / 1.8V power rails, I2C bus (GPIO8/9), 1-Wire bus (GPIO6).
4. **Layer 4 (Bottom Physiological Contacts):** MAX30102 optical window, optional ENIG gold GSR pads, thermally moated DS18B20 skin slug (`PAD3`) / `J3` flex-tail header.

> **Antenna Keepout Rule:** The area directly beneath the ESP32-S3 PCB antenna on Layer 1, 2, 3, and 4 must have **ZERO copper planes, traces, or ground fills** for at least 5 mm around the antenna edge to prevent Bluetooth range degradation.

---

## 6. How to Order on JLCPCB or PCBWay (Step-by-Step)

1. **Export Gerber & Drill Files:** Open the project in KiCad or EasyEDA and export standard Gerber RS-274X files.
2. **Upload to JLCPCB.com:**
   - Select **PCB Dimensions:** `34 mm × 26 mm`.
   - Select **Layers:** `4 Layers`.
   - Select **Thickness:** `1.0 mm` (lightweight and low profile).
   - Select **Surface Finish:** **ENIG (Electroless Nickel Immersion Gold)**. *(Essential: ENIG is required for non-toxic, biocompatible skin contact on the GSR pads and thermal slug).*
3. **Select SMT Assembly:**
   - Upload the provided Bill of Materials: [`hardware/pcb/BOM_LCSC_JLCPCB.csv`](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/hardware/pcb/BOM_LCSC_JLCPCB.csv).
   - Upload the centroid component placement file (`.CPL` or `.POS`).
4. **Order Confirmation:** Review the automated 3D component alignment preview and checkout. 5 assembled boards will arrive in 7–10 days.

---

## 7. How to Use the Assembled Wearable

1. **Attach the Battery:** Plug a standard **3.7V 180mAh–250mAh LiPo battery** (size `402030` or `502030`, dimensions ~30 mm × 20 mm × 4.5 mm) into connector `J2`.
2. **Flash the Firmware:** Plug a USB-C cable into connector `J1` and upload:
   ```bash
   arduino-cli compile --fqbn esp32:esp32:esp32s3 hardware/esp32s3/endo_twin_wearable_ble
   arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:esp32s3 hardware/esp32s3/endo_twin_wearable_ble
   ```
3. **Snap into Enclosure:** Place the PCB into the 3D-printed curved pod housing (see [`hardware/pcb/ENCLOSURE_3D_PRINTING_SPECS.md`](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/hardware/pcb/ENCLOSURE_3D_PRINTING_SPECS.md)).
4. **Wear on Wrist or Upper Arm:** Thread an elastic 20 mm or 22 mm Whoop-style strap through the side loops. Fasten with moderate tension so the bottom optical dome and gold pads make snug, continuous skin contact.
5. **Open Patient Workstation:** Launch `./START.sh patient`. The application auto-detects the wearable over BLE, transitions the topbar badge to `🟢 Wearable Connected`, and starts streaming real-time digital twin biometrics!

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
