# ENDO-TWIN NEXUS — 3D-Printable Wearable Pod Enclosure Specs

> **Whoop 4.0 / Ultrahuman Inspired Mechanical Enclosure**  
> *Outer Dimensions: 37.0 mm (L) × 29.0 mm (W) × 8.2 mm (H)*  
> *Weight: ~7.5 grams (Enclosure + PCB + Battery)*

---

## 1. Mechanical Architecture Overview

The enclosure consists of a **Two-Piece Snap-Fit Shell** engineered for high-accuracy skin contact, environmental airflow, and maximum wearing comfort:

```
                  EXPLODED VIEW OF WEARABLE ENCLOSURE
                  
       ┌──────────────────────────────────────────────────┐
       │             TOP LID (POLYCARBONATE / RESIN)      │
       │  • Ø 1.5mm Barometric Vent Hole (Gore-Tex patch) │
       │  • Ø 2.0mm Clear Acrylic Light Pipe (BH1750)     │
       │  • Dual 20mm Integrated Fabric Strap Wings       │
       └────────────────────────┬─────────────────────────┘
                                │ Snap-Fit Latches
       ┌────────────────────────▼─────────────────────────┐
       │   3.7V 200mAh LiPo Cell (30mm x 20mm x 4mm)      │
       └────────────────────────┬─────────────────────────┘
                                │
       ┌────────────────────────▼─────────────────────────┐
       │   ENDO-TWIN 4-Layer PCB (34mm x 26mm x 1.0mm)    │
       └────────────────────────┬─────────────────────────┘
                                │ Bottom Sealing Gasket
       ┌────────────────────────▼─────────────────────────┐
       │            BOTTOM BASE (CURVED ERGONOMIC)        │
       │  • Domed Optical Sensor Aperture (0.8mm proud)   │
       │  • 2x Exposed Gold GSR Pad Apertures             │
       │  • 1x Direct Skin Thermal Copper Slug Window     │
       │  • Gentle 80mm Radius Curvature to Fit Wrist     │
       └──────────────────────────────────────────────────┘
```

---

## 2. Key Dimensional Specifications

| Feature | Dimension | Engineering Purpose |
| :--- | :--- | :--- |
| **Length (L)** | 37.0 mm | Sits flat across any wrist or bicep without overhang |
| **Width (W)** | 29.0 mm | Standard compact fitness pod width |
| **Height / Thickness (H)** | 8.2 mm | Ultra-low profile, easily slides under shirt sleeves |
| **PCB Cavity** | 34.4 mm × 26.4 mm × 1.2 mm | 0.2 mm clearance for clean snap-in PCB retention |
| **Battery Cavity** | 31.0 mm × 21.0 mm × 4.5 mm | Houses standard `402030` or `502030` LiPo cell |
| **Optical Dome Height** | +0.8 mm | Raised central dome exerts gentle micro-pressure on skin capillaries |
| **Optical Aperture** | Ø 5.5 mm | Dual window for 525nm green LED and photodiode |
| **GSR Pad Apertures** | 2× Ø 7.5 mm | Direct contact for ENIG gold electrodes |
| **Thermal Window** | 5.5 mm × 5.5 mm | Direct skin exposure for copper thermal slug |
| **Strap Slot Width** | 20.5 mm × 2.0 mm | Fits all standard 20 mm Whoop-style hook-and-loop elastic straps |
| **Barometric Vent** | Ø 1.5 mm | Covered with ePTFE membrane for BME280 humidity/pressure readings |

---

## 3. Recommended Materials & 3D Printing Settings

### For Prototype Printing (FDM / Resin):
* **Best Choice (SLA / DLP Resin):** **Tough 2000 or Bio-Compatible Medical Resin** (e.g., Formlabs BioMed Clear / Amber).
  - *Layer Height:* 0.05 mm (50 microns).
  - *Advantage:* Perfectly smooth, waterproof finish with zero skin abrasion.
* **Alternative (FDM Filament):** **PETG or PLA+** (avoid standard ABS which can irritate sensitive skin).
  - *Nozzle Diameter:* 0.2 mm or 0.4 mm.
  - *Layer Height:* 0.12 mm.
  - *Infill:* 100% solid for structural rigidity.

---

## 4. Optical & Water Sealing Assembly Tips

1. **Optical Barrier Gasket:** Cut a tiny 1 mm thick piece of black silicone foam or rubber O-ring to fit tightly between the green LED and photodiode aperture. This prevents internal light bleeding (Whoop 4.0 optical isolation principle).
2. **Water-Resistant Acoustic/Barometric Vent:** Place a small sticker-type **ePTFE hydrophobic vent patch** (available on AliExpress / LCSC, search: *IP67 acoustic vent membrane*) over the inside of the 1.5 mm top vent hole. This allows air pressure and humidity to reach the BME280 while blocking liquid sweat and splash droplets.
3. **Skin Comfort Curvature:** The bottom shell has a continuous **$R=80\text{ mm}$ cylindrical radius** contouring the natural curve of the dorsal or volar wrist, eliminating localized pressure points during sleep.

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
