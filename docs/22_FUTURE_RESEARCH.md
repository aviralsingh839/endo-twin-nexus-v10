# 22 - Future Research - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Current Scope (Implemented)
- PPG-derived HR, HRV, activity, temp, GSR
- Signal processing filtering baseline artifact quality missing handling
- Feature extraction HR HRV GSR motion temp quality
- Disease modules PCOS, Sleep, Cardiometabolic, Autonomic risk signals only clinical validation NOT ESTABLISHED
- Multimodal fusion
- Chrono-metabolic fingerprinting circadian autonomic variability activity temp metabolic longitudinal experimental research
- Ultrasound pipeline loading preprocessing quality checks segmentation inference visualization confidence training evaluation storage no invented accuracy
- Local database 18 tables SQLite local-first
- Patient Android app Kivy offline-first dashboard/profile/measurements/symptoms/cycle/results/reports/sharing/find care accessibility
- Doctor PC app PySide6 dashboard/patient management/physiological data/advanced analysis/ultrasound/longitudinal/notes/reports
- Doctor Android app Kivy mobile review patient list/search/profiles/recent measurements/trends/screening results/ultrasound/reports/notes/follow-up not duplicate full PC
- Care discovery FIND CARE map/list distance/specialty/address/hours/services/contact/directions/verification status provider directory separate from private records OSM directions no API key
- Supply discovery sensor accessories/monitoring equipment/menstrual-care/general supplies no prescription sales
- Public website serious modern scientific Home What is Problem How it Works Technology Patient App Doctor App Care Discovery Research Benefits Safety Privacy Documentation
- Demo mode entire workflow without physical sensors DEMO/SIMULATED labeled
- Security local auth role separation PATIENT/DOCTOR/ADMIN encrypted storage prototype controlled export audit logging minimal collection no cloud upload
- Testing database/sensor/signal processing/artifact/missing/reconnection/permissions/report/import/export/Android UI/PC UI/AI/ultrasound plus failure conditions unplug/corrupt/no internet/empty DB/invalid/damaged image/interrupted/duplicate/unauthorized
- Documentation 25 docs

## Future Research (Not Implemented Without Dataset - Marked as Future)
- Cancer detection: requires clinical dataset, not implemented, marked future research
- Alzheimer: requires dataset, not implemented
- Infectious disease: requires dataset, not implemented
- Kidney disease: requires dataset, not implemented
- Liver disease: requires dataset, not implemented
- Thyroid: requires dataset, not implemented
- Additional disease modules only with dataset, validation, clinical collaboration
- Do NOT add unsupported modules without dataset
- Mark as Future research

## Why Not Implement Without Dataset?
- Scientific integrity
- Avoid fabricated AI
- Avoid false claims
- Class 11 research honest limitations
- Never fabricate patient records
- Never label synthetic as clinical
- Never mix REAL/SYNTHETIC silently

## Potential Future With Proper Collaboration
- Larger clinical datasets with ethics approval
- Subject-level split validation
- Clinical validation with professional evaluation
- Regulatory considerations if medical device
- Currently research/prototype not medical device not diagnosis

## Why This Matters?
Science/clarity/reproducibility/explainability/honest limitations over enterprise architecture, keep offline, Do NOT hard-code fake confidence percentages, distinguish screening/research vs diagnosis.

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
