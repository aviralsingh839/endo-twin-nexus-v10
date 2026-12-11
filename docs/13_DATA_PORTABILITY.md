# 13 - Data Portability - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
Controlled export/import/backup/restore/encrypted package, deliberate sharing not automatic, default without cloud, local-first.

## Export
- export_patient_data patient_id -> dict with patient profiles symptoms cycles sessions reports exported_at label EXPORTED_PACKAGE note research data export not medical record local-first
- Controlled: patient can export own data only, doctor only authorized patients, permission check
- Format: JSON dict, includes disclaimer research / risk-screening not diagnosis
- Audit logged

## Import
- import_patient_data data -> new patient_id
- Validates package has patient_id and data
- Creates new patient with imported data
- Audit logged
- If encrypted, decrypt via EncryptionManager

## Backup
- backup_database backup_path -> Path
- SQLite backup via conn.backup
- File path, parent mkdir
- No cloud upload default

## Encrypted Package
- EncryptionManager: Fernet if cryptography available, else prototype base64 with PROTOTYPE_ENCRYPTED label NOT secure
- Key path: DATA_DIR/.chrono_key
- encrypt data str -> token str, decrypt token -> data
- Prototype fallback NOT secure labeled clearly

## Deliberate Sharing
- Patient-to-doctor deliberate controlled
- Not automatic upload
- Doctor sharing tab in patient app: controlled sharing/export of selected info local-first
- Grant access: grant_access patient_id doctor_id granted_by -> access_id audit logged
- Check access: check_access patient_id doctor_id -> bool
- Patient cannot access other patient, doctor only authorized patients

## Audit
- AuditLogger log_path DATA_DIR/audit.log
- log user_id action resource details success -> entry dict timestamp user_id action resource details success
- Append JSON per line

## Why?
Privacy, local-first, no unnecessary cloud upload, patient control, research prototype.

## Testing
Report generation/import/export/android UI/PC UI/AI/ultrasound plus failure conditions unplug/corrupt/no internet/empty DB/invalid/damaged image/interrupted/duplicate/unauthorized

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
