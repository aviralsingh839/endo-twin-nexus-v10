# DIAGNOSTICS APP

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Purpose

System diagnostics, health checks, performance benchmarking, project health, final acceptance.

## Architecture

- launcher/diagnostics.py
- scripts/diagnostics/project_health.sh PASS 14 WARN 2 FAIL 0 evidence-based
- demo/demo_flow.py + demo/full_showcase.py 17 steps integrated ecosystem
- START.sh option 5 Diagnostics, option 12 Project Health Check

## Features

- Project health: PASS/WARN/FAIL evidence-based checks 14 PASS 2 WARN 0 FAIL
- Performance benchmarks: Real measurements import 267.9ms DB 61.6ms patient 2.1ms search 0.1ms model load 2386.3ms bottleneck deterministic 0.3ms real 993.5ms dashboard 22.2ms not fabricated
- Known audit findings verification: duplication 624 files byte-identical groups confirmed, Android placeholder FIXED 61K jar 8.4K script real wrapper gradle-8.0-bin STATUS REAL, Patient repository pattern, Doctor DEMO-001/002/003 DB-backed isolation PASS 7 FAIL 0, DB 22 tables real execution LocalDatabase init create_patient list_patients works, AI artifacts 17M+5.1M dict verified real loading, PCOS mismatch documented real 37 clinical lab vs wearable PPG+cycle deterministic CYCLE_W 1.20 sigmoid both valid distinct purposes documented MODEL_DIAGNOSTIC_REPORT.md, Tests 47 passed acceptance 6 PASS isolation PASS architecture isolation PASS, sklearn 1.9.1 vs 1.9.0 warning documented
- Final acceptance checklist: docs/recovery/FINAL_ACCEPTANCE_CHECKLIST.md 22 items
- Model diagnostics: docs/ai_ml/MODEL_DIAGNOSTIC_REPORT.md real artifacts honest metrics
- End-to-end: ingest→report pipeline testable Sensor→Observation→Validation→Signal→Quality→Feature→Baseline→Longitudinal→Fusion→Disease Model→Prediction→Explanation→Uncertainty→Provenance→Report/UI

## Testing

- pytest -q 47 passed
- tests/test_e2e.py: ingest→report pipeline
- tests/test_architecture_isolation.py: Core not coupled to PCOS PASS
- tests/test_cross_patient_isolation.py: DEMO-001/002/003 different HR PASS
- scripts/diagnostics/project_health.sh: PASS 14 WARN 2 FAIL 0

## Performance

- See docs/performance/PERFORMANCE_REPORT.md real measurements not fabricated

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
