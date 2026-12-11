# 04 - Signal Processing - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
Preserves src/signal_processing/*

## Filtering
- PPG: bandpass 0.5-4 Hz for HR, lowpass for baseline
- Motion: lowpass for activity
- Temp: median filter for outliers
- GSR: lowpass tonic, highpass phasic

## Baseline Removal
- PPG baseline drift removal
- GSR tonic/phasic separation
- Temp baseline

## Artifact Detection
- Motion artifact: MPU6050 correlation with PPG
- PPG artifact: amplitude, HR outlier
- GSR artifact: sudden jumps
- Quality scores 0-1 per channel
- Source labeling

## Missing Handling
- Short gaps: interpolation with quality penalty
- Long gaps: mark missing, not fabricate
- Graceful handling unavailable/disconnected/noisy/missing/invalid/serial failure/partial

## Quality Control
SensorQualityControl:
- Channel quality per timestamp
- Overall session quality
- Artifact flags
- Reason codes

## Feature Extraction
RealtimeFeatureExtractor:
- HR bpm, resting HR
- HRV RMSSD, SDNN, pNN50 (derived)
- GSR tonic, phasic per min
- Motion index, activity level (established)
- Skin temp C, room temp C, temp slope (established)
- Pulse amplitude, SpO2
- Quality scores

Distinguishes established/derived/experimental/ML/clinical, explainability.

## Why?
Scientific clarity, reproducibility, explainability, honest limitations.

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
