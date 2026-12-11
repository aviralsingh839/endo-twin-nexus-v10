# 24 - Performance - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Ordinary Hardware
Avoid heavy cloud, expensive APIs, proprietary paid, unnecessary frameworks. Prefer free/open-source: Python, PySide6, PyQtGraph, NumPy, Pandas, PySerial, sklearn, Kivy. Do NOT introduce Dash/Plotly/Flask/Electron/browser dashboard unless architectural reason not replacing existing.

## Local Database
- SQLite file DATA_DIR/chrono_twin_nexus_v8_3_plus.db
- 18 tables, indexes on patient_id, session_id, anonymous_id
- Seeded 4 demo providers 5 supplies small
- Queries: list_patients, search_patients, get_nearby_providers distance filter simple not haversine for demo performance
- Backup via conn.backup

## Signal Processing
- Filtering: NumPy, low computational cost
- Feature extraction: real-time 20Hz feasible on ordinary hardware
- Quality control: per sample quality 0-1, artifact flags

## AI/ML
- sklearn models, small datasets 541 rows, 10 subjects 30 days
- Training: seconds on ordinary hardware
- Inference: milliseconds
- No heavy cloud, no expensive APIs

## Ultrasound
- Image loading: PIL/OpenCV if available, else placeholder
- Preprocessing: resize normalize denoise
- Quality checks: blur exposure anatomy visibility
- No heavy GPU required for prototype, CPU inference if model available
- Do not invent accuracy, state if insufficient

## Desktop Doctor App
- PySide6, PyQtGraph time-series visualization
- Preserves src/ui/main_window.py V8.3
- Enhanced main_enhanced.py fallback console demo if PySide6 not available
- 1400x900 window, tabs, QListWidget, QTextEdit

## Android Apps
- Kivy, offline SQLite, local-first
- TabbedPanel, BoxLayout, GridLayout, ScrollView
- Console demo fallback if Kivy not available
- APK via Buildozer, ordinary Android device

## Website
- Static HTML/CSS/JS, no backend, no heavy frameworks
- Responsive, mobile support, serious modern scientific
- No excessive animations
- Clean typography, accessible colors

## Care Discovery
- Local providers list, OSM directions URL no API key
- No heavy map SDK, list view offline, map tiles optional

## Why Performance Matters?
Class 11 project accessible, offline-first, no expensive APIs, reproducible, science/clarity/reproducibility/explainability/honest limitations over enterprise architecture keep offline.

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
