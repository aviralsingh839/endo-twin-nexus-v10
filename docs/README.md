# ENDO-TWIN V8.6 Documentation

## CBSE Science Exhibition 2026–2027 (Official Registration & Submission)
- [Final Registration Uploads & Printables](cbse_exhibition_2026_2027/final_registration_uploads/) — Ready-to-upload PDF reports, mentor recommendations, 234-word description, and A4/A3 printables.
- [CBSE Master Exhibition Dossier Suite](cbse_exhibition_2026_2027/README.md) — Exhaustive 10-document suite covering synopsis, investigatory report, research paper, trifold board plan, judging rubrics, and defense scripts.

## Current operating guides
- `getting_started/QUICKSTART.md`
- `BUILD.md`
- `BUILD_GUIDE.md`
- `ANDROID_BUILD_GUIDE.md`
- `WORKSTATIONS_AND_CONNECTION.md`
- `LIVE_SENSOR_PROCESSING.md`
- `V8.6_RELEASE_NOTES.md`
- `applications/PATIENT_ANDROID.md`
- `applications/PATIENT_DESKTOP.md`
- `applications/DOCTOR_DESKTOP.md`
- `11_DOCTOR_ANDROID_APP.md`
- `SCIENCE_GUARDRAILS.md`

V8.6 workstation flow: startup-only DEMO/LIVE selection, processed live sensor monitoring, richer Doctor review, single-patient Patient Workstation and explicit provenance.

`docs/legacy/` remains historical reference, not the current workflow.

## V8.6.1 reference UI + science

- [UI System](UI_SYSTEM_V8_6_1.md) — reference-inspired design language, component rules, responsive Android strategy.
- [Scientific Methods](SCIENTIFIC_METHODS_V8_6_1.md) — evidence gates, PPG/HRV methodology, PCOS reasoning and engineering performance notes.
- [Science Guardrails](SCIENCE_GUARDRAILS.md) — provenance, diagnostic boundaries, validation requirements and safety language.

## Website

The static ENDO-TWIN research portal lives in `../website/`. Launch it with `./START.sh website` from the project root. The legacy launcher paths `LAUNCH/WEBSITE.sh` and `launchers/WEBSITE.sh` are preserved for compatibility.

- [Prototype Lab](PROTOTYPE_LAB.md) — add local patients and run hardware/packet/module acceptance tests from the Doctor Workstation.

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
