# 01 - Project Overview - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

> **Current Project Title:** ENDO-TWIN NEXUS: A Multimodal Non-Invasive Digital Hormone Twin Framework for Longitudinal Gynecological & Endocrine Risk Stratification
> **Latest System Version:** V8.6.1 / V9.5 (Active Production)
> **CBSE Science Exhibition:** Sub-Theme: Health, Hygiene & Biomedical Technologies

## What is CHRONO-PCOS?
Local-first multimodal AI-assisted PCOS/PCOD risk pre-screening research ecosystem combining physiological sensing, signal processing, multimodal analysis, AI/ML, ultrasound, longitudinal tracking, patient accessibility, doctor review, local storage, care discovery, educational resources.

Tagline: Sense • Model • Predict • Personalize • Connect

## What it IS
- Research prototype for physiological signal research
- Risk pre-screening tool (not diagnosis)
- Educational demonstration of chrono-metabolic fingerprinting
- Local-first, offline-capable ecosystem
- Patient + Doctor + Care Discovery + Public Website integrated

## What it IS NOT
- Not a medical device
- Not a diagnostic tool (Rotterdam criteria required, requires clinician)
- Not a replacement for professional medical evaluation
- Not claiming to diagnose PCOS, only research risk signals

## Architecture
Sensors (Analog Optical PPG GPIO4, GSR Conductance GPIO5, DS18B20 Temp GPIO6, MPU6050 6-DoF I2C on ESP32-S3, CP3 Protocol with CRC-16) → Signal Processing → Feature Extraction → Baseline Calibration → Disease Modules (risk signals only) → Fusion → Chrono-Metabolic Fingerprint → Screening Results (not diagnosis) → Reporting → Local DB → Patient/Doctor Apps/Care Discovery/Website

## Components
- Patient Android App (Native Kotlin/Compose & PySide6, offline-first)
- Doctor Android App (mobile review)
- Doctor PC App (PySide6, preserves V8.3 src/ui/main_window.py)
- Local Database (SQLite 18 tables, no cloud upload)
- Analysis Engine (signal processing, AI/ML, ultrasound, chrono-metabolic)
- Care Discovery (FIND CARE map/list, providers, supplies, OSM directions)
- Public Website (serious modern scientific, no private records)
- Demo Mode (entire workflow without sensors, labeled DEMO/SIMULATED)

## Scientific Foundation
- PPG-derived HR/HRV (established/derived)
- GSR/EDA (established)
- Motion activity (established)
- Skin temp (established)
- Chrono-metabolic fingerprint (experimental research)
- ML predictions (risk signals, not diagnosis, confidence, limitations)

## Safety
Research/prototype, not replacement for professional consultation, avoid definitive diagnosis, prescriptions, treatment orders, unsupported claims, fabricated stats.

## Why?
Class 11 research innovation: physiological sensing, signal processing, AI/ML, local-first privacy, patient accessibility, doctor review, scientific honesty (limitations, provenance, explainability).

## Version History
V8.1 - Wrist PPG + disease modules
V8.3 - Ultrasound + improved architecture
V8.3+ - Full patient-doctor ecosystem, local DB, care discovery, website, Android apps

## Branding
Primary: ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)
Historical: CHRONO-TWIN NEXUS V8.3 (keep in old notes)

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
