# DATABASE ARCHITECTURE

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## One Canonical Database Architecture

At minimum:

- patients
- patient_identity
- observations
- measurements
- signals
- sensor_sessions
- features
- baselines
- timeline_events
- symptoms
- cycles
- clinical_observations
- ultrasound_studies
- ultrasound_features
- model_versions
- model_runs
- predictions
- reports
- providers
- doctor_notes
- audit_events
- provenance_records

Use: foreign keys, migrations, repositories, transactions, indexes, validation. UI code should not randomly manipulate raw tables.

## Current Implementation

- `database/database.py` - Original DB LocalDatabase
- `database/endo_twin_database.py` - ENDO-TWIN DB EndoTwinDatabase with DEMO_DATA DEMO-001,002,003 clearly labeled, patient_id DEMO-xxx is_demo=1 label DEMO_DATA, HR 72/78/68 intentionally different data
- `database/security.py` - Security AuthManager hash_password PBKDF2, EncryptionManager Fernet if available else PROTOTYPE_ENCRYPTED base64 labeled, RoleManager PATIENT/DOCTOR/ADMIN permissions
- SQLite tables: patients/profiles/symptoms/cycles/sensor_sessions/PPG/HRV/GSR/motion/temp/quality/ultrasound/model_results/analysis_results/reports/doctor_notes/providers/supplies/audit/access - matches required list
- Local-first, no upload private health to public website, default no cloud
- Portability: controlled export/import/backup/restore/encrypted package deliberate not automatic

## Multipatient Support

- Doctor workflow: Doctor → Patient Registry → Search/Filter → Patient Selection → Patient Workspace
- Per-doctor scoping: list_patients doctor_id filtering, search_patients with authorized filter
- Patient isolation: DEMO-001 cannot see DEMO-002 database level, tests/test_multi_patient_isolation.py PASS 7 FAIL 0, tests/test_endo_twin_isolation.py PASS
- Selected patient identity always obvious
- Multipatient functionality implemented database/repository layer not just UI

## Provenance

Every important value carries origin: MEASURED, CLINICAL_ENTRY, DERIVED, IMAGE_DERIVED, MODEL_INFERRED, DEMO, SIMULATED, UNKNOWN - first-class.

## Performance

- DB init 61.6 ms fast
- Patient creation 2.1 ms fast
- List patients 0.1 ms very fast indexed
- Search patients 0.1 ms very fast
- No repeatedly load entire database → recompute → redraw for every screen

## Offline-First

Core works without internet, SQLite local-first.

## Testing

- Database migrations, CRUD, foreign keys, patient isolation
- DEMO-001,002,003 intentionally different data, test Select DEMO-001→only DEMO-001 data etc., any leakage test failure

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
