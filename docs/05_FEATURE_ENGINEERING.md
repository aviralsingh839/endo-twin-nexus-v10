# 05 - Feature Engineering - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Established Measurements (Directly Measured)
- HR bpm: MAX30102 PPG peak detection, quality 0-1, source MEASURED
- Skin temp C: DS18B20 direct, quality, source MEASURED
- Motion: MPU6050 accelerometer magnitude, activity level, source MEASURED
- GSR raw: direct, source MEASURED

## Derived Features (Calculated)
- HRV RMSSD ms: from HR time series, quality, source DERIVED, limitations PPG-derived less accurate than ECG
- HRV SDNN, pNN50: derived
- Resting HR: derived low activity
- GSR tonic: lowpass filtered, derived
- GSR phasic per min: highpass, derived
- Activity level %: classified from motion, derived
- Temp slope C per min: derivative, derived
- Pulse amplitude, SpO2: IR/RED ratio, derived

## Experimental Research Signals
- Circadian rhythm: sleep-wake estimation HR/HRV 24h pattern, model-inferred, experimental, limitations not polysomnography
- Autonomic regulation: HRV+GSR combination, experimental
- Metabolic signal: multimodal HR, HRV, activity, temp, GSR hypothesized metabolic regulation, experimental, not clinical
- Chrono-metabolic fingerprint: combination circadian, autonomic, variability, activity, temp, metabolic, longitudinal, experimental, not diagnosis
- Longitudinal trend: deviation from personal baseline, experimental, requires history

## ML Predictions
- PCOS associated risk: PCOSModule v8.3.0 low/moderate/high, NOT diagnosis, clinical validation NOT ESTABLISHED
- Sleep circadian disruption: SleepModule
- Cardiometabolic risk signal: CardiometabolicModule
- Autonomic regulation signal: AutonomicModule
All ML: model name/version, input data, data quality, confidence, features, limitations, never hide uncertainty.

## Clinical Interpretation
Requires professional evaluation, Rotterdam criteria, not provided by system, research/risk-screening only.

## Baseline Calibration
BaselineCalibrator: personal baseline, population not used for diagnosis, longitudinal tracking, deviation personal baseline.

## Explainability
Each feature: source, quality, confidence if ML, limitations, explainability text. Example: RMSSD reflects parasympathetic activity, lower values may indicate autonomic dysregulation research signal.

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
