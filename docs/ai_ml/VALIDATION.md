# VALIDATION - ENDO-TWIN V8.3+

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Validation Strategy

- CV: 5-fold stratified-group patient-level split, GroupKFold by subject for PPG quality
- No leakage: patient-level split, synthetic excluded, leaky columns Pregnant/Abortions/HCG dropped
- Honest metrics: ROC AUC 0.9594 not 100%, ROC AUC 0.624 low disclosed
- Engineering validation only, clinical validation NOT ESTABLISHED

## Tests

- tests/test_model_loading.py: Real artifact loading verified, dict model feature_names target meta, calibrated probability not hard-coded
- tests/test_pcos_model.py: Inference works, output low/moderate/high, confidence from model not hard-coded
- tests/test_ppg_quality.py: Quality model loading, 15 features, blended 40%
- tests/test_determinism.py: Deterministic path 0.3 ms, confidence computed not hard-coded

## Isolation

- tests/test_cross_patient_isolation.py: DEMO-001/002/003 HR 72/78/68 different, DB-backed, no leakage
- tests/test_architecture_isolation.py: Core no direct PCOS import, dynamic importlib, general dashboard no PCOS knowledge

## What We Do NOT Claim

- Clinical validation NOT ESTABLISHED
- Not diagnosis, research risk signal
- No 100% accuracy, no fake confidence
- No clinical superiority, regulatory approval
- Encourage professional consultation

## Future Validation

- Separate test set not just CV
- Prospective data
- Clinical collaboration
- Dataset versioning DVC
- Experiment tracking MLflow Research Lab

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
