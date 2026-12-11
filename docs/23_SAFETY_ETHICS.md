# 23 - Safety & Ethics - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Medical Safety
- Research/prototype not replacement for professional medical evaluation
- Avoid definitive diagnosis, medication prescriptions, treatment as orders, unsupported claims, fabricated stats
- Encourage professional consultation
- Rotterdam criteria required for PCOS diagnosis, requires clinician, ultrasound + clinical
- System is research / risk-screening only, not diagnosis
- Disclaimer everywhere: Research / risk-screening output — not a medical diagnosis

## What System Does NOT Do
- Does NOT diagnose PCOS/PCOD
- Does NOT prescribe medication
- Does NOT provide treatment as orders
- Does NOT claim 100% accurate
- Does NOT use stock AI doctor imagery exaggerated promises fake hospital branding
- Does NOT upload private health to public website
- Does NOT automatically share data, deliberate controlled sharing only
- Does NOT hard-code fake confidence percentages
- Does NOT fabricate patient records
- Does NOT label synthetic as clinical
- Does NOT mix REAL/SYNTHETIC silently

## What System DOES Do
- Provides research risk signals
- Physiological deviation research signals
- Requires clinical evaluation disclaimer
- Educational demonstration
- Local-first privacy
- Patient accessibility
- Doctor review workflow
- Care discovery provider directory separate from private records
- Supply discovery no prescription sales

## Limitations
- Engineering validation only, clinical validation NOT ESTABLISHED
- PPG-derived HRV less accurate than ECG, motion artifacts affect
- Skin temp not core temp, affected by environment
- Wrist activity not whole-body calorimetry
- Sleep-wake from wrist PPG model-inferred not polysomnography requires validation
- Metabolic signal experimental research not clinical metabolic measurement requires validation
- Chrono-metabolic fingerprint experimental research not diagnosis
- Ultrasound quality UNKNOWN by design unless computed, inference requires trained model, if insufficient state insufficient never fabricate percentages, provenance CLINICALLY-ENTERED vs IMAGE-DERIVED fusion weight 0.20
- Small datasets synthetic labeled SYNTHETIC public PCOS_data.csv 541 rows wrist_ppg synthetic cohort 10 subjects 30 days 6 scenarios 60 days
- Model transparency name/version/input/data quality/confidence/features/limitations never hide uncertainty

## Ethics
- Minimal collection no unnecessary personal info anonymous_id PXXXXX
- Local-first no cloud upload default
- Patient cannot access other patient doctor only authorized patients
- Controlled export/import/backup/restore/encrypted package deliberate sharing not automatic
- Audit logging
- Provider verification statuses verified/pending/unverified/demo never falsely label real doctor/clinic verified prototype allow demo clearly marked
- Supply discovery separate no prescription-drug sales no auto medication no treatment decisions

## Why?
Class 11 research innovation scientifically honest, scientific integrity, avoid fake medical claims.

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
