# 21 - Deployment - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Requirements
- Python 3.9+
- PySide6, pyqtgraph, numpy, pandas, sklearn, pyserial, joblib, pytest (requirements.txt)
- For Android: Kivy, Buildozer, Android SDK/NDK
- For website: static hosting (GitHub Pages, Netlify, etc.)
- Ordinary hardware, avoid heavy cloud/expensive APIs/proprietary paid/unnecessary frameworks

## Local Setup
```bash
git clone <repo>
cd chrono-pcos-v8.1
pip install -r requirements.txt
python -m src.app  # V8.3 existing app
python -m desktop.doctor_app.main_enhanced  # Enhanced doctor PC console demo
python -m database.database  # Test DB
python -m provider_network.care_discovery  # Test care discovery
python -m core.chrono_metabolic  # Test fingerprint
python android/patient_app/main.py  # Patient Android console demo (Kivy if available)
python android/doctor_app/main.py  # Doctor Android console demo
```

## Database
- Location DATA_DIR/chrono_twin_nexus_v8_3_plus.db
- 18 tables, seeded 4 demo providers 5 supplies
- Backup: LocalDatabase.backup_database(path)

## Desktop Doctor App
- PySide6 GUI: preserves src/ui/main_window.py
- Enhanced: desktop/doctor_app/main_enhanced.py
- Run: python -m desktop.doctor_app.main_enhanced --gui or src.app

## Android Apps
- Patient: android/patient_app/main.py Kivy TabbedPanel Dashboard/Profile/Measurements/Symptoms/Cycle/Results/Find Care
- Doctor: android/doctor_app/main.py Kivy patient list/search/profiles/recent measurements/trends/screening results/ultrasound/reports/notes/follow-up
- Build APK: Buildozer spec, offline SQLite, local-first
- buildozer android debug

## Provider Network
- CareDiscoveryEngine, SupplyDiscoveryEngine
- Seeded demo providers, OSM directions no API key

## Website
- website/index.html, style.css, script.js
- Static hosting, no private records, no backend required
- Serious modern scientific design

## Demo Mode
Demo patient, simulated sensor, signal processing, AI, chrono-metabolic, ultrasound, risk-screening, doctor dashboard, report, every simulated labeled DEMO/SIMULATED

## Testing
- pytest tests/ -k not hardware -q
- Manual tests via python -m modules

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
