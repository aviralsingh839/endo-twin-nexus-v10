# 20 - Demo Mode - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
Strong demonstration workflow entire workflow without physical sensors DEMO/SIMULATED DATA labeled.

## Demo Patient
- Anonymous_id P12345 demo
- Age 22 BMI 23.5 USER-ENTERED
- Cycle length 28 days regular USER-ENTERED
- Symptoms: irregular cycle mild notes free text USER-ENTERED

## Simulated/Recorded Sensor
- Synthetic cohort 10 subjects 30 days 6 scenarios 60 days wrist_ppg
- Public PCOS_data.csv 541 rows
- Demo mode in patient app: Connect Sensor USB/BLE vs Demo Mode Simulated button
- Label SIMULATED or DEMO clearly
- Never label synthetic as clinical
- Never mix REAL/SYNTHETIC silently

## Signal Processing
Filtering, baseline removal, artifact detection, quality control on simulated data, quality scores 0-1, artifact detection still works.

## AI
- PCOSModule v8.3.0 pcos_associated_risk low confidence 0.75 data quality 0.85 clinical validation NOT ESTABLISHED
- SleepModule circadian_disruption_pattern moderate confidence 0.68
- Fusion multimodal risk signal
- Model transparency name/version/input/data quality/confidence/features/limitations never hide uncertainty

## Chrono-Metabolic
- Circadian rhythm experimental research quality 0.9
- Autonomic regulation derived feature quality 0.9
- Metabolic signal experimental research quality 0.8
- Fingerprint with provenance

## Ultrasound
Demo image if available, quality check UNKNOWN by design unless computed, inference requires trained model if insufficient state insufficient never fabricate percentages.

## Risk-Screening
Research / risk-screening output — not a medical diagnosis, understandable language Data quality Good, encourage professional consultation.

## Doctor Dashboard
Patient overview recent assessments quality pending reviews longitudinal, patient management create/search/open/archive/history, physiological data raw/filtered PPG HR HRV GSR motion temp quality artifacts visualization time-series, advanced analysis circadian autonomic metabolic fingerprint multimodal AI, ultrasound all V8.3 capabilities, longitudinal comparison, doctor notes, reports professional with disclaimer.

## Report
Professional report with disclaimer Research / risk-screening output — not a medical diagnosis, model transparency, provenance, limitations.

## Every Simulated Labeled DEMO/SIMULATED
- Session label DEMO or SIMULATED
- Data label DEMO/SIMULATED
- Provider demo badge Demo Provider verification_status demo is_demo 1
- Supply demo description Demo product educational

## Science-Fair Demonstration Flow (17 Steps)
1. Introduction: What is ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027) Sense•Model•Predict•Personalize•Connect research prototype not medical diagnosis
2. Problem: PCOS/PCOD challenges need accessible research tools not diagnosis
3. Hardware: Show Nano pod MAX30102 MPU6050 DS18B20 GSR 20Hz $CP2 wiring firmware
4. Patient Android App: Open patient app dashboard data collection status sensor status recent measurements quality cycle previous sessions notifications
5. Patient Profile: Basic profile questionnaire cycle symptoms minimal USER-ENTERED
6. Measurements: Sensor connection guided measurement PPG HR HRV GSR motion temp quality graceful handling unavailable/disconnected/noisy demo mode simulated
7. Symptoms: Structured symptom logging type severity notes USER-ENTERED not diagnosis
8. Cycle Tracking: Dates length irregularity symptoms notes not diagnosis
9. Signal Processing: Filtering baseline removal artifact detection missing handling quality control feature extraction HR HRV GSR motion temp quality distinguish established/derived/experimental/ML/clinical explainability
10. AI/ML: Disease modules PCOS Sleep Cardiometabolic Autonomic risk signals only confidence quality limitations clinical validation NOT ESTABLISHED fusion multimodal
11. Chrono-Metabolic Fingerprinting: Circadian autonomic variability activity temp metabolic longitudinal experimental research not diagnosis provenance
12. Ultrasound: Loading preprocessing quality checks segmentation inference visualization confidence training evaluation storage no invented accuracy state if insufficient never fabricate percentages provenance CLINICALLY-ENTERED vs IMAGE-DERIVED
13. Results: Patient view understandable language Data quality Good not raw technical unless advanced research risk-screening not diagnosis
14. Doctor Review: Doctor PC app dashboard patient overview recent assessments quality pending reviews longitudinal patient management create/search/open/archive/history physiological data raw/filtered PPG HR HRV GSR motion temp quality artifacts visualization time-series advanced analysis circadian autonomic metabolic fingerprint multimodal AI ultrasound longitudinal comparison doctor notes reports professional disclaimer, Doctor Android mobile companion patient list/search/profiles/recent measurements/trends/screening results/ultrasound/reports/notes/follow-up not duplicate full PC
15. Reports: Professional reports with Research / risk-screening output — not a medical diagnosis model transparency
16. Care Discovery: FIND CARE map/list distance/specialty/address/opening hours/services/contact/directions/verification status example Nearby ABC Women's Clinic 1.2km Gynecology Verified View Directions, provider directory separate from private records, supply discovery sensor accessories/monitoring equipment/menstrual-care/general supplies no prescription-drug sales no auto medication no treatment decisions
17. Public Website: Home tagline What is Problem What It Is NOT/IS How it Works flow Sensors→Signal Processing→Feature Extraction→Multimodal AI→Chrono-Metabolic Fingerprinting→Risk Screening→Doctor Review Technology Arduino/PPG/HR/HRV/GSR/motion/temp/ultrasound/AI/signal processing Patient App Doctor App Care Discovery Research hypothesis/methodology Benefits without unsupported claims Safety limitations Privacy local-first Documentation links to 25 docs, serious modern scientific avoid excessive animations/fake claims/stock AI doctor/exaggerated promises/100% accurate/fake hospital branding clean typography/scientific diagrams/clear sections/accessible colors/responsive/mobile/strong identity, one coherent ecosystem common terminology/data model/scientific foundation/identity/UI/safety language polished Class 11 research/innovation scientifically honest

## Integrated Ecosystem Not Unrelated Apps
All components share common terminology/data model/scientific foundation/identity/UI/safety language.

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
