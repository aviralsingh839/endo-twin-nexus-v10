# 07 - Ultrasound Module - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
Preserves V8.3 ultrasound pipeline, no invented accuracy.

## Pipeline
1. Loading: image path, format check, size check
2. Preprocessing: resize, normalize, denoise
3. Quality Checks: blur, exposure, anatomy visibility, quality score UNKNOWN by design unless computed, provenance CLINICALLY-ENTERED vs IMAGE-DERIVED
4. Segmentation: cyst detection, morphology, if model available
5. Inference: requires trained model, if insufficient training data state insufficient, never fabricate percentages, confidence None unless computed
6. Visualization: overlay, confidence map
7. Storage: ultrasound_records table, patient_id, image_path, cyst_size_mm, volume_cc, morphology, quality, source, confidence, label

## Quality Gate
UNKNOWN by design, provenance distinction.

## Training
If training: need clinical ultrasound dataset, not synthetic as clinical, never label synthetic as clinical, never fabricate patient records.

## Evaluation
- If model exists: evaluate on held-out clinical data
- If not: state model accuracy not established
- No 100% accurate claims

## Storage
- Local SQLite ultrasound_records
- Image path, not BLOB for performance
- Label REAL vs SYNTHETIC

## Safety
Ultrasound analysis is research, not diagnosis, requires clinical evaluation, Rotterdam criteria requires ultrasound + clinical.

## Why?
Scientific integrity, avoid fake medical claims.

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
