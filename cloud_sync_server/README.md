# ENDO-TWIN NEXUS — Cloud Sync & Server-Compute Backend

Completely isolated inside `cloud_sync_server/` (zero external pip packages required; safe to remove or restore without affecting any existing project files).

## Run Locally (1 command)
```bash
python3 cloud_sync_server/app.py --port 8787
```

## Deploy Free on Render (No Credit Card)
1. Push `cloud_sync_server/` to GitHub.
2. Go to **https://render.com** → **New → Web Service** → connect your repo.
3. Set:
   - **Root Directory:** `cloud_sync_server`
   - **Runtime:** Python 3
   - **Build Command:** *(leave empty)*
   - **Start Command:** `python3 app.py --host 0.0.0.0 --port $PORT`
   - **Instance Type:** Free
4. Click **Create Web Service** → copy your live `https://endo-twin-cloud-sync.onrender.com` URL!

## API Endpoints
- `GET  /health` — Server health check
- `POST /api/auth/register` — Register patient or doctor account (`username`, `password`, optional `doctor_username` & initial `baseline`)
- `POST /api/auth/login` — Log in from Android App, Patient PC, or Doctor PC (returns Bearer `token` + `baseline`)
- `GET  /api/twin/baseline` — Fetch patient's PC self-learned baseline
- `PUT  /api/twin/baseline` — Update patient's self-learned baseline
- `POST /api/twin/sync` — Upload cycle logs, symptoms, or ESP32-S3 wearable readings
- `POST /api/compute/branch` — Run server-side 5-branch screening using the patient's self-learned Z-scores
- `GET  /api/twin/summary` — Fetch synced twin summary (strictly patient-isolated)
- `GET  /api/doctor/patients` — Doctor workstation remote view (returns only linked patients)
- `POST /api/doctor/link` — Link a patient account to a doctor's username

## Desktop & Mobile Integration
- **Live Render Server:** `https://endo-twin-nexus-v10.onrender.com`
- **PC Self-Learning Onboarding:** `src/personal_twin/onboarding.py` (Tab 5: `☁️ Cloud Login & Sync`) automatically registers/syncs username, password, doctor link, and self-learned baseline.
- **Doctor Workstation Cloud Remote Mode:** `cloud_sync_server/doctor_cloud_widget.py` embedded in `desktop/doctor_app/main_enhanced.py` (`./LAUNCH/DOCTOR_PC.sh` → **Open Cloud Remote** — zero USB needed).
- **Standalone PC Cloud Portal:** `.venv/bin/python3 cloud_sync_server/pc_cloud_portal.py`
- **Android V10.0 App:** `android/patient/.../network/CloudSyncClient.kt` + `CloudAccountDialog.kt` (pulls PC self-learned baseline, computes 5 branches on server, and auto-uploads live ESP32-S3 BLE vitals).

## Run Tests
```bash
.venv/bin/pytest cloud_sync_server/test_cloud_sync.py -v
```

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
