# MIGRATION PLAN - ENDO-TWIN from V8.1

Date: 2026-09-19
Version: 8.3+ → ENDO-TWIN
Status: IMPLEMENTED

## Original V8.1

- chrono_pcos_project V8/ with src/, models/, data/, docs/, arduino/, tests/
- 208 files, many duplicates with src/ (97 files) byte-identical groups
- Android placeholder gradlew 226/336 bytes echo exit 1
- Hard-coded DEMO-001,002,003 in UI
- Hard-coded confidence 0.75 in many example paths
- Database 22 tables but sparse demo DB

## Migration to ENDO-TWIN

General Core (src/endo_twin/):
- patient management → src/endo_twin/core/patient.py PatientIdentity
- sensors → src/endo_twin/physiology/ general
- signal acquisition → src/serial_io/ preserved
- signal processing → src/signal_processing/ + src/endo_twin/signals/ general
- feature extraction → src/core/feature_extraction.py + src/endo_twin/features/ general
- baseline → src/core/personal_baseline.py + src/endo_twin/baseline/ general
- longitudinal → src/core/longitudinal_engine.py + src/endo_twin/longitudinal/ general
- database → database/ general + disease-specific references disease_model_id
- reports → reports/ general + disease_models/chrono_pcos/reports/ specific
- provenance → endo_twin/provenance/ + src/endo_twin/provenance/ general MEASURED/CLINICALLY_ENTERED/IMAGE-DERIVED/MODEL-INFERRED/DEMO_DATA/UNKNOWN first-class
- model registry → src/endo_twin/models/model_registry.py general + disease
- uncertainty → src/endo_twin/uncertainty/ general
- visualization → src/ui/ general

PCOS-Specific (disease_models/chrono_pcos/):
- PCOS features, risk logic, model, ultrasound, chrono-metabolic, reports

Preserved: Original scientific work PPG filtering artifact handling HR HRV motion temp GSR sensor communication streaming feature extraction personal baseline longitudinal sleep/circadian chrono-metabolic multimodal fusion ultrasound PCOS modelling reports model artifacts datasets database hardware

Fixed: Real Gradle wrappers 61K jar + 8.4K script, hard-coded inference labeled EXAMPLE_DATA, core no direct PCOS import dynamic importlib plugin loading

One canonical location per purpose.

## Folder Mapping

- src/ → platform/endo_twin/ target (current src/endo_twin/ already close)
- disease_models/chrono_pcos/ → disease_models/chrono_pcos/ already matches
- apps/main/ → apps/endo_twin_desktop/
- desktop/doctor_app/ → apps/doctor_desktop/
- android/patient_app/ + android/patient/ → apps/patient_android/
- android/doctor_app/ + android/doctor/ → apps/doctor_android/
- chrono_pcos_project V8/ → archive/legacy_versions/ (preserve)
- LAUNCH/ launchers/ launcher/ → archive/legacy_launchers/ (preserve) + START.sh canonical
- models/ → models/registry/production/experimental/metadata
- database/ → database/schema/migrations/repositories/seed
- hardware/arduino/ → hardware/arduino/sensors/wiring
- data/ → data/demo/synthetic/public
- scripts/run/build/diagnostics/ → scripts/run/build/test/diagnostics/setup
- tests/ → tests/unit/integration/database/cross_patient/architecture/apps/end_to_end/
- docs/ → docs/recovery/benchmarks/architecture/science/ai_ml/applications/performance/hardware/testing/archive/
- artifacts/android/ → artifacts/android/ endo-twin-patient-debug.apk endo-twin-doctor-debug.apk

## Tests

- TEST1 general dashboard no PCOS knowledge PASS
- TEST2 3 models CHRONO-PCOS True PASS disease-specific module
- TEST3 main without disease model dashboard works general sections PASS true general architecture
- TEST4 extensibility dummy future models Future Cardio/Sleep total 3 PASS can add without rewriting core
- TEST5 preserves original functionality signal pcos_associated_risk level low PASS migration preserved
- TEST6 isolation PASS 7 FAIL 0 no cross-contamination

All 6 PASS after migration.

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
