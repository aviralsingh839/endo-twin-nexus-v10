# 15 - Public Website - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
Public website structure Home tagline, What is, Problem, How it Works flow Sensors→Signal Processing→Feature Extraction→Multimodal AI→Chrono-Metabolic Fingerprinting→Risk Screening→Doctor Review, Technology Arduino/PPG/HR/HRV/GSR/motion/temp/ultrasound/AI/signal processing, Patient App, Doctor App, Care Discovery, Research hypothesis/methodology, Benefits without unsupported claims, Safety limitations, Privacy local-first, Documentation links to 25 docs.

## Structure
- Home: tagline Sense•Model•Predict•Personalize•Connect, subtitle research ecosystem, disclaimer Research Prototype Not Medical Diagnosis, CTA Learn More View Apps GitHub, architecture preview Sensors→...→Doctor Review
- What is: What it IS (research prototype, risk pre-screening, educational, local-first, patient+doctor+care+website) and What it IS NOT (not medical device, not diagnostic, not replacement, not claiming diagnose)
- Problem: PCOS/PCOD challenges, need for accessible research tools, not diagnosis
- How it Works: flow-diagram 9 steps icons Sensors Signal Processing Feature Extraction Personal Baseline Longitudinal Multimodal AI Chrono-Metabolic Fingerprinting Risk Screening Doctor Review
- Technology: 3 cards Arduino (Nano pod MAX30102 MPU6050 DS18B20 GSR 20Hz $CP2, Mega hub ECG mic FSR BME280 OLED), Signal Processing (filtering baseline artifact quality missing handling feature extraction baseline calibration), AI/ML (PCOSModule SleepModule CardiometabolicModule AutonomicModule fusion chrono-metabolic fingerprint model transparency no fake confidence)
- Patient App: dashboard/profile/measurements/symptoms/cycle/results/reports/sharing/find care Kivy offline SQLite APK Buildozer accessibility large readable multilingual-ready offline-first local-first
- Doctor App: Doctor PC (dashboard/patient management/physiological data/advanced analysis/ultrasound/longitudinal/notes/reports professional dense PySide6 PyQtGraph) Doctor Android mobile companion patient list/search/profiles/recent measurements/trends/screening results/ultrasound/reports/notes/follow-up not duplicate full PC
- Care Discovery: Nearby example provider cards demo View Directions Contact, verification status verified/pending/unverified/demo never falsely label, OSM directions no API key offline-first, provider directory separate from private records
- Supply Discovery: sensor accessories/monitoring equipment/menstrual-care/general supplies no prescription sales no auto medication no treatment decisions
- Research: hypothesis chrono-metabolic fingerprint may show research signals related to PCOS-associated patterns, methodology physiological sensing signal processing multimodal AI, benefits without unsupported claims educational research accessible local-first privacy
- Safety: warning box limitations list research/prototype not replacement avoid definitive diagnosis/medication prescriptions/treatment as orders/unsupported claims/fabricated stats encourage professional consultation Rotterdam required
- Privacy: local-first tables offline optional services role system PATIENT own data DOCTOR authorized ADMIN provider directory encrypted storage prototype audit logging minimal collection no cloud upload patient cannot access other patient
- Documentation: links to 25 docs 01_PROJECT_OVERVIEW to 25_RESEARCH_METHODOLOGY explain WHAT and WHY
- Footer: Class 11 Research Innovation Project, GitHub, disclaimer research prototype not medical device

## Design
Serious modern scientific avoid excessive animations/fake claims/stock AI doctor/exaggerated promises/100% accurate/fake hospital branding, use clean typography/scientific diagrams/clear sections/accessible colors/responsive/mobile/strong identity.

## Files
- website/index.html: full V8.3+ public site responsive meta nav logo ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027) hero tagline disclaimer CTA architecture preview sections footer
- website/style.css: serious modern scientific/health-technology CSS variables primary #0f172a secondary #1e293b accent #0ea5e9 text #0f172a bg #ffffff bg-alt #f8fafc border #e2e8f0, no excessive animations, clean typography, responsive, mobile support
- website/script.js: minimal JS smooth scrolling nav links, no fake medical claims, console logs research prototype not medical device

## Why?
Public info, no private records, scientific honest, educational, no fake hospital branding.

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
