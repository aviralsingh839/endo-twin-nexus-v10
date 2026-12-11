# 16 - Security & Privacy - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Principles
- Local-first, no cloud upload of private health data default
- Minimal collection, no unnecessary personal info
- Role separation
- Encrypted storage prototype
- Controlled export
- Audit logging
- Patient cannot access other patient, doctor only authorized patients

## Auth
- AuthManager: hash_password password salt -> salt hashed SHA256 PBKDF2 100000 iterations, verify_password
- Users table: user_id, username UNIQUE, password_hash, role patient/doctor/admin, created_at, last_login, is_active
- create_user username password role -> user_id, authenticate username password -> dict or None, audit logged
- Prototype hashing, production would use bcrypt

## Encryption
- EncryptionManager: key_path DATA_DIR/.chrono_key, Fernet if cryptography available else prototype base64 PROTOTYPE_ENCRYPTED label NOT secure
- encrypt data str -> token, decrypt token -> data
- Encrypted storage prototype, labeled

## Role System
- PATIENT: own_data, measurements, results, manage, share - own data only, cannot access other patient
- DOCTOR: authorized_patients, review, analysis, notes, reports - only authorized patients via patient_doctor_access
- ADMIN: provider_directory, system_config, demo_data, verification - prototype manage provider directory system config demo data verification
- RoleManager: ROLES dict permissions description, check_permission role permission -> bool, can_access_patient requester_role requester_id patient_id access_list -> bool patient only own doctor only authorized admin all

## Access Control
- patient_doctor_access table: access_id, patient_id FK, doctor_id FK users, granted_at, granted_by, is_active
- grant_access patient_id doctor_id granted_by -> access_id audit logged
- check_access patient_id doctor_id -> bool
- list_patients doctor_id filter authorized only
- Patient cannot access other patient, doctor only authorized patients

## Audit Logging
- AuditLogger log_path DATA_DIR/audit.log parent mkdir
- audit_records table: audit_id, user_id FK, patient_id FK, action, details_json, timestamp, ip_address
- _log_audit user_id patient_id action details -> audit_id
- log user_id action resource details success -> entry timestamp user_id action resource details success append JSON per line file
- Actions: create_user, login, create_patient, add_doctor_note, grant_access, import_patient_data, export

## Data Portability
- DataPortabilityManager: db, encryption_mgr
- export_patient_package patient_id requester_id requester_role include_sensitive -> package export_version 8.3+ exported_at exported_by role patient_id data disclaimer research data export not medical diagnosis controlled sharing local-first encryption encrypted/prototype_obfuscation audit logged, permission check patient only own doctor authorized, encrypt sensitive if needed
- import_package package importer_id importer_role -> new_id validate patient_id data, decrypt if encrypted, import, audit
- backup_database backup_path -> Path SQLite backup conn.backup

## Minimal Collection
- Anonymous_id PXXXXX not real name required
- Age, BMI USER-ENTERED minimal
- No unnecessary personal info
- Symptoms, cycles USER-ENTERED
- Sensor data labeled REAL/SIMULATED/DEMO

## No Cloud Upload
- Default without cloud
- Local SQLite
- Do NOT upload private health to public website
- Provider directory separate from private records
- Optional internet: provider directory/map/updates/controlled sync only, not private health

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
