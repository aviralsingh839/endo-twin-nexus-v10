# 18 - Offline-First Design - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Principle
Core works without internet: patient records, sensor collection, signal processing, AI inference, ultrasound, reports, historical, local DB
Internet optional: provider directory, map tiles, updates, controlled sync

## Core Offline
- Patient records: LocalDatabase SQLite, no cloud
- Sensor collection: SerialManager, PacketParser $CP2, local processing
- Signal processing: Filtering, BaselineRemoval, ArtifactDetection, QualityControl, RealtimeFeatureExtractor local Python
- AI inference: ModelTrainer, ModelEvaluator, disease modules local sklearn, no API
- Ultrasound: local loading preprocessing quality checks segmentation inference if model local
- Reports: local generation ReportGenerator
- Historical: local DB queries
- Local DB: SQLite file

## Optional Internet
- Provider directory: list_providers, search_providers, get_nearby_providers local seeded demo, optional update from remote if available but not required
- Map: OSM directions URL https://www.openstreetmap.org/directions?from=&to= no API key, map tiles optional, list view works offline
- Updates: app updates optional, not required for core
- Controlled sync: deliberate sharing not automatic, patient-to-doctor export/import package, not automatic upload, user initiates

## Why Offline-First?
- Privacy: no cloud upload of private health data default
- Accessibility: works in low connectivity areas
- Class 11 project: no expensive cloud APIs
- Research: local-first

## Implementation
- Database: SQLite file DATA_DIR/chrono_twin_nexus_v8_3_plus.db
- No network calls in core analysis
- Provider network: local seeded demo providers, OSM URL generation no API key, offline-first
- Website: static HTML/CSS/JS, no private records, no backend required for core info
- Android: Kivy + local SQLite, APK via Buildozer, offline

## Testing No Internet
- Disconnect internet, run patient app, doctor app, sensor collection (demo mode), signal processing, AI inference, reports, historical - all should work
- Provider directory: should show seeded demo providers even offline
- Map: list view works offline, map tiles may not load but directions URL can be opened when online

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
