# 08 - Chrono-Metabolic Fingerprinting - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Definition
Combines circadian, autonomic, variability, activity, temp, metabolic, longitudinal into fingerprint with clear provenance and explainability.

## Components

### Circadian
- Sleep-wake estimation from HR/HRV 24h pattern
- Category: experimental_research, model-inferred
- Quality: PPG quality
- Source: PPG-derived sleep-wake estimation
- Limitations: not polysomnography, requires validation
- Explainability: estimated from HR/HRV circadian variation, 24h pattern

### Autonomic
- HRV RMSSD, GSR
- Category: derived_feature + experimental_research
- Quality: HRV quality, GSR quality
- Source: PPG-derived HRV time-domain RMSSD, GSR tonic/phasic
- Limitations: PPG-derived HRV less accurate than ECG, motion artifacts
- Explainability: RMSSD reflects parasympathetic activity

### Variability
- HRV metrics, activity variability
- Category: derived_feature
- Quality: PPG quality
- Source: PPG HR variability
- Limitations: requires good quality PPG
- Explainability: variability metrics from HR time series

### Activity
- MPU6050 accelerometer
- Category: established_measurement
- Quality: motion quality 0.8
- Source: MPU6050 accelerometer activity counts
- Limitations: wrist activity not whole-body calorimetry
- Explainability: accelerometer magnitude classified sedentary/light/moderate

### Temperature
- DS18B20 skin temp
- Category: established_measurement
- Quality: temp quality 0.8
- Source: DS18B20 skin temperature sensor
- Limitations: skin temp not core temp, affected by environment
- Explainability: direct temperature measurement circadian variation

### Metabolic
- Multimodal combination HR, HRV, activity, temp, GSR
- Category: experimental_research
- Quality: min quality scores
- Source: multimodal combination hypothesized relate to metabolic regulation
- Limitations: experimental not clinical metabolic measurement requires validation
- Explainability: research combination autonomic, activity, temperature patterns

### Longitudinal
- Personal baseline deviation
- Category: experimental_research
- Quality: 0.6 requires history
- Source: personal baseline comparison longitudinal tracking
- Limitations: requires sufficient history baseline calibration needed
- Explainability: deviation from personal baseline not population norm

## Implementation
ChronoMetabolicFingerprint class in core/chrono_metabolic/__init__.py
- add_component, build_from_features(features, quality_scores), get_summary_text understandable language

## Output
Fingerprint dict version, components (name, value, category, quality, confidence, source, limitations, explainability), disclaimer research/experimental not diagnosis, provenance V8.3+.

## Disclaimer
Research / experimental chrono-metabolic fingerprint - not a medical diagnosis, requires clinical evaluation.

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
