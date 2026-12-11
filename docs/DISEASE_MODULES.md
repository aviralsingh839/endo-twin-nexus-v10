# DISEASE MODULES & MULTI-DISEASE EXPANSION - ENDO-TWIN NEXUS (V8.6.1 / V9.5)

> **Supported Branches:** 1. PCOS/PCOD (Rotterdam Phenotypes A, B, C, D) | 2. Endometriosis (Pelvic Risk) | 3. Type 2 Diabetes (Glycemic Insulin Resistance) | 4. POTS (Autonomic Sympathovagal Strain) | 5. Thyroid Dysregulation

## Initial Modules

### Module A - PCOS / Reproductive-Metabolic

Keeps and improves V8.1 PCOS pipeline.

**Inputs:**
- age, BMI, menstrual-cycle info, clinical variables, glucose/metabolic where available, HR, HRV, activity, sleep/circadian, temp trends, GSR/stress, ultrasound structured features

**Distinguishes:**
1. Clinical-variable prediction
2. Wearable physiological signals
3. Ultrasound-derived features
4. Combined/fused research estimate

**Language:** PCOS-associated physiological and clinical risk signals, never "wearable detects PCOS"

**Formula:** See MULTI_DISEASE_MODEL.md

**Provenance breakdown:** clinical, wearable, longitudinal, ultrasound, metabolic - computed, not hard-coded

**Limitations:** Research-only, requires Rotterdam criteria, wearable alone cannot diagnose, ultrasound UNKNOWN until validated dataset, not clinically validated

---

### Module B - Sleep / Circadian

**Uses:** activity, movement, HR, HRV, resting HR, temp trends, sleep duration/timing/regularity, day/night activity pattern

**Outputs:** sleep regularity signal, circadian disruption signal, recovery signal, persistent deviation

**Never diagnoses sleep disorders**

**Language:** sleep-related risk signal or circadian disruption pattern

**Method:** See MULTI_DISEASE_MODEL.md - duration, regularity, circadian, recovery weighted

**Persistence:** Checks last 20 points, avg regularity <60 for 5+ days → persistent

---

### Module C - Cardiometabolic (research-oriented)

**Features:** resting HR, HRV, activity, BMI, age, BP if entered, glucose if entered, sleep, temp, longitudinal changes

**Outputs:** cardiometabolic risk signal, reduced activity trend, elevated RHR trend, metabolic data flag

**Never claims diabetes/hypertension/CVD diagnosis**

**Method:** See MULTI_DISEASE_MODEL.md - RHR, HRV, activity, clinical metabolic, baseline deviations

**Signals:** reduced_activity_trend, elevated_resting_hr_trend, metabolic_data_flag, cardiometabolic_risk_signal

---

### Module D - Autonomic / Stress Regulation

**Uses:** HRV, resting HR, GSR, activity, sleep, temp

**Explainable estimator separating ACUTE SIGNAL from PERSISTENT LONGITUDINAL CHANGE**

**Not mental-health diagnosis**

**Method:** See MULTI_DISEASE_MODEL.md - HRV, GSR, stress, acute vs persistent separation

**Signals:** acute_autonomic_signal, persistent_autonomic_deviation, intermittent_stress_pattern, autonomic_regulation_signal

**Notes:** Recovery score, sleep <6h may affect autonomic balance

---

## Future Modules

Marked "Future research module - not implemented" - no fake datasets:

- thyroid, renal, hepatic, infectious, oncology, neurodegenerative

**Requirements to implement:**
- Appropriate dataset
- Validated features
- Scientifically defensible target labels

**Registry:** GLOBAL_REGISTRY.list_future() returns future modules, create returns None

---

## Module API

Consistent interface for all modules, allows adding without rewriting core.

See MULTI_DISEASE_MODEL.md for details.

---

## Confidence Separation

Model confidence vs data quality vs clinical validation - three different concepts, never conflated.

Never display "78% chance of PCOS" unless calibrated probability for exact target.

Instead: level low/moderate/elevated/high + confidence + data quality + validation NOT ESTABLISHED

---

## Explainability Mandatory

Every risk signal explains main contributing factors with drivers list and limitations.

Example:
```
Persistent change detected
Drivers:
- resting HR increased from baseline
- HRV decreased
- sleep regularity decreased
- activity decreased

These changes are not specific to one disease and should not be interpreted as a diagnosis.
```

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
