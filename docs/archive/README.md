# ARCHIVE - LEGACY VERSIONS

Date: 2026-09-19
Version: 8.3+
Status: PRESERVED

## Purpose

Preserve original V8.1 functionality, legacy launchers, duplicate generations for audit trail. Do not delete working science.

## Contents

- archive/legacy_versions/: chrono_pcos_project V8/ 208 files, src/ 97 files, core/ 8 files, endo_twin/ 22 files, desktop/ 6 files, android/ 38 files, launcher/ 10 files, launchers/ 19 files, LAUNCH/ 23 files - total 624 files byte-identical duplicate groups confirmed via md5sum
- archive/legacy_launchers/: LAUNCH/ launchers/ launcher/ multiple launchers consolidated to ONE canonical START.sh 12 options
- archive/docs/: Old docs if any

## Audit

Duplication confirmed: core/ 8 files src/ 97 endo_twin/ 22 chrono_pcos_project V8/ 208 desktop/ 6 android/ 38 launcher/ 10 launchers/ 19 LAUNCH/ 23 total 624 files byte-identical duplicates qr_encoder.py packet_parser.py ecg.py etc.

See docs/benchmarks/REFERENCE_REPOSITORY_AUDIT.md and docs/performance/PERFORMANCE_REPORT.md for verification.

## Policy

- Never delete original scientific work
- Preserve working V8.1 functionality Nano pod Mega hub
- Consolidate duplicates to ONE canonical location per purpose
- Keep historical V8.1 references in old notes, rename primary to CHRONO-TWIN NEXUS V8.3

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
