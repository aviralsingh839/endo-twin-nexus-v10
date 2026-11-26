# ENDO-TWIN NEXUS — Multimodal AI Digital Hormone Twin

> **Research / Risk-Screening Innovation Prototype**  
> *Not a medical device. Not clinically validated. Does not produce a medical diagnosis.*  
> *Clinical decisions must be made by qualified healthcare professionals.*

---

## 🏆 CBSE National Science Exhibition (2026–2027) Official Suite

This project has been developed for the **CBSE Science Exhibition (Senior Category, Classes XI–XII)** under the sub-theme *Health, Hygiene & Biomedical Technologies / Digital Healthcare Innovations*.

| Document | Purpose / Audience | Link |
| :--- | :--- | :--- |
| **Project Synopsis** | Official CBSE 2-3 page proforma entry | [**`01_CBSE_EXHIBITION_PROJECT_SYNOPSIS.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/01_CBSE_EXHIBITION_PROJECT_SYNOPSIS.md) |
| **Investigatory Project File** | 13-Chapter Comprehensive Senior School Report | [**`02_CBSE_INVESTIGATORY_PROJECT_REPORT.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/02_CBSE_INVESTIGATORY_PROJECT_REPORT.md) |
| **Scientific Research Paper** | IEEE-formatted publication-grade research paper | [**`03_RESEARCH_PAPER_ENDO_TWIN_NEXUS.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/03_RESEARCH_PAPER_ENDO_TWIN_NEXUS.md) |
| **Development Progress History** | Chronological engineering evolution (V1.0 → V9.5) | [**`04_DEVELOPMENT_PROGRESS_HISTORY_COMPLETE.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/04_DEVELOPMENT_PROGRESS_HISTORY_COMPLETE.md) |
| **Showcase & Presenter Guide** | Easy-language walkthrough, pitches, analogies & Q&A | [**`05_SHOWCASE_AND_PRESENTER_GUIDE.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/05_SHOWCASE_AND_PRESENTER_GUIDE.md) |
| **Tri-Fold Display Board Plan** | 4ft × 3ft booth graphics, typography & table layout | [**`06_CBSE_EXHIBITION_TRIFOLD_DISPLAY_BOARD_PLAN.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/06_CBSE_EXHIBITION_TRIFOLD_DISPLAY_BOARD_PLAN.md) |
| **Teacher Guide & Scoring Rubric** | 100-mark rubric alignment & NCERT curriculum links | [**`07_CBSE_TEACHER_AND_JUDGING_RUBRIC_GUIDE.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/07_CBSE_TEACHER_AND_JUDGING_RUBRIC_GUIDE.md) |
| **Presentation Deck & Script** | 15-Slide Master Deck with word-for-word speaker notes | [**`08_PRESENTATION_SLIDES_AND_SPEAKER_SCRIPT.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/08_PRESENTATION_SLIDES_AND_SPEAKER_SCRIPT.md) |
| **Documentation Master Index** | Executive summary & directory map | [**`docs/cbse_exhibition_2026_2027/README.md`**](file:///home/aviralsingh/Pictures/endo-twin-nexus-v8.3/docs/cbse_exhibition_2026_2027/README.md) |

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
* **Dedicated Patient Workstations (Per Disease Branch):**
  ```bash
  # 1. PCOS & Reproductive-Endocrine Patient Twin Cockpit:
  ./START.sh patient-pcos
  
  # 2. Endometriosis & Adenomyosis Patient Lesion & Flare Cockpit:
  ./START.sh patient-endo
  
  # 3. Type 2 Diabetes & Cardiometabolic Glycemic & HOMA-IR Cockpit:
  ./START.sh patient-diabetes
  
  # 4. POTS & Autonomic Dysregulation Orthostatic Active Stand Cockpit:
  ./START.sh patient-pots
  
  # 5. Thyroid & Basal Metabolism Diurnal Temperature & RMR Cockpit:
  ./START.sh patient-thyroid
  ```
* **Patient Workstation (Interactive Branch Picker & Live Auto-Detect):**
  ```bash
  ./START.sh patient             # General Live Auto-Detect
  ./START.sh patient-demo        # Simulation Demo
  ./START.sh patient <branch>    # Direct dynamic branch route
  ```
* **Doctor Workstation (Unified Multi-Branch Cockpit & Cross-Disease Roster):**
  ```bash
  ./START.sh doctor
  ```
* **Standalone AI Model Training Studio (Dedicated App):**
  ```bash
  ./START.sh model-trainer
  # Or: ./LAUNCH/MODEL_TRAINER.sh
  ```
* **Unified Clinical & Engineering Workstation:**
  ```bash
  ./START.sh unified
  ```
* **Self-Learning Personal Model:**
  ```bash
  ./START.sh self-learning
  ```
* **Run Automated Tests (149/149 Tests Green):**
  ```bash
  ./START.sh test
  # Or directly via pytest:
  pytest
  ```

---

## 5. Trained AI Screening Models & Honest Evaluation

> **Clinical Evaluation Notice:** Retrospective, single-site public clinical cohort (`data/public/PCOS_data.csv`, $N=541$; 177 PCOS+, 364 Normal Controls). Intended strictly for non-invasive risk screening and clinical decision support under clinician supervision. Does not provide a standalone primary medical diagnosis.

All models are audited via **Repeated Stratified 5x5 Cross-Validation (25 folds, zero test-fold leakage)** with empirical 95% bootstrap confidence intervals:

* **Tier A: Wearable-Feasible + Clinical Symptoms (15 features, zero labs / ultrasound):**
  * **ROC-AUC:** **`0.8842`** (95% CI: `[0.8706, 0.8982]`)
  * **Balanced Accuracy:** **`78.3%`** | **PR-AUC:** **`0.7890`**
  * **Sensitivity @ 90% Specificity:** **`69.9%`** | **ECE:** **`0.0318`**
  * **Clinical Gate Verdict:** **`PASS`**
* **Tier B: Tier A + Laboratory Biomarkers (22 features, AMH/LH/FSH/TSH/PRL/RBS/Vit D):**
  * **ROC-AUC:** **`0.8844`** (95% CI: `[0.8703, 0.8977]`) | Gate Verdict: **`PASS`**
* **Tier C: Tier B + Ultrasound Morphology (25 features, Antral Follicles & Endometrium):**
  * **ROC-AUC:** **`0.9569`** (95% CI: `[0.9490, 0.9648]`) | Gate Verdict: **`PASS`**
  * *Note: Antral follicle count defines Rotterdam diagnosis, explaining the metric jump. Tier A represents genuine wearable screening capability.*
* **Secondary Conditions (Transparent Clinical Guideline Engines):**
  * **Type 2 Diabetes & Insulin Resistance:** ADA 2024 Standards of Care rule flag.
  * **Hypertension & Cardiovascular Strain:** ACC/AHA 2017 Blood Pressure guideline flag.
  * **Metabolic Syndrome & Central Adiposity:** NCEP-ATP III / IDF Consensus criteria flag.
  * **Hypothyroidism:** ATA Guideline mandate (`NEEDS TSH LAB TEST`). (Removes circular ML predicting rules from their own inputs).

### How to Test Any Test Subject:
```bash
# 1. Run pre-packaged benchmark clinical scenarios with Explainable AI (XAI) Waterfall:
python src/predict_pcos.py --benchmark

# 2. Test a custom test subject via JSON:
python src/predict_pcos.py --subject '{"age": 24, "bmi": 28.1, "cycle_irregular": true, "cycle_length": 48, "hirsutism": true, "glucose": 116, "follicles": 15}'

# 3. Run Computer Vision Ultrasound Follicle Analysis AI:
python -m src.disease_modules.ultrasound_cv_ai

# 4. Run Longitudinal Ovulation & Cycle Forecaster:
python -m src.disease_modules.cycle_forecaster

# 5. Generate Publication-Grade Vector PDF Clinical Dossier (SHA-256 seal):
python -m src.utils.pdf_clinical_dossier

# 6. Test ESP32-S3 BLE GATT Wireless Telemetry Stream:
python -m src.serial_io.ble_reader

# 7. Launch interactive terminal questionnaire:
python src/predict_pcos.py --interactive

# 8. Re-train models anytime:
python src/train_models.py
```

---

## 6. Workstation Navigation Architecture

### Patient Workstation (Clean Patient-Centric Architecture):
1. **Dashboard:** Patient ID, connection watchdog badge (`🟢 Wearable Connected` / `🔴 Wearable Disconnected`), live vital cards, **BH1750 Circadian Photoperiod & BME280 Ambient Environmental Telemetry card**, and real-time live graph.
2. **My Digital Twin:** Conceptual physiological twin explanation, anthropometric profile, learned baseline distribution ($\mu \pm \sigma$), circadian profiles, and confidence indicators.
3. **Live Monitoring:** Wearable connection manager, real-time flatline/active waveform monitor, and sensor health checks.
4. **Wearable Device:** Port selector, hardware auto-discovery, and raw packet diagnostics.
5. **Data Logger:** Session telemetry recording and CSV data exports.
6. **Cycle & Symptoms:** Menstrual cycle tracker, symptom logging, and luteal phase thermal shift tracking.
7. **AI Health Risk:** Risk pre-screening assessments and clinical confidence indicators.
8. **⚕️ PCOD Complications & Healing:** Multi-system Remission Index (0–100%), 6-domain complication risk cards (Glycemic, Cardiovascular, Adiposity/MASLD, Endometrial, Sleep Apnea, Autonomic), 30/60/90-day predictive recovery curves, and personalized chronotherapy protocols.
9. **Doctor Insights:** Physician notes and clinical recommendations.
10. **My Reports:** Patient summary report generator with HL7 FHIR R4 export.
11. **Settings:** Preferences and local database backups.

*(Note: Developer model training and accuracy auditing have been migrated out of the Patient Workstation to the standalone studio `LAUNCH/MODEL_TRAINER.sh`)*.

### Standalone AI Model Training Studio (`LAUNCH/MODEL_TRAINER.sh`):
* Dedicated engineering & clinical research application (`desktop/model_trainer_app.py`).
* Train and evaluate primary PCOS ensemble and 5 complication models on custom datasets (CSV/JSON).
* Live holdout testing on arbitrary test cases with cumulative accuracy auditing.
* Confusion matrix, ROC-AUC curves, and 1-click model artifact export (`.joblib`, `.json`).

### Zero Fake Data & Disconnected Watchdog:
* **Strict Zero-Fabrication Policy:** When the wearable is disconnected, waveforms render a flat isoelectric oscilloscope baseline marked `"⚠️ WEARABLE DISCONNECTED — NO LIVE SIGNAL"`.
* Metric cards display `"--"` / `"Waiting..."` instead of synthetic dummy values.
* An automatic 1.5s packet watchdog in live mode monitors `$CP3` packet timestamps, ensuring that telemetry is only rendered when authentic hardware signals are streaming.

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

## 7. Flashing the Wearable Firmware

Ensure Arduino CLI is installed with ESP32 board definitions:
```bash
# Compile and flash to connected ESP32-S3
arduino-cli compile --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:adafruit_feather_esp32s3 hardware/esp32s3/endo_twin_wearable
```

---

## 8. Android Native Apps (Kotlin + Compose)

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

## 9. Automated Testing & Quality Assurance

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
