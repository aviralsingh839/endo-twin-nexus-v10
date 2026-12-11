# LONGITUDINAL MODELLING - ENDO-TWIN V8.3+

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Temporal Priority

Support: session, hour, day, week, month, cycle, long-term trajectory

Include: change from baseline, persistence, recovery, variability, missingness, context

Do not infer trends from inadequate data.

## Implementation

- src/core/longitudinal_engine.py, src/endo_twin/longitudinal/general_longitudinal.py, endo_twin/longitudinal/longitudinal_engine.py
- Session-level hourly daily weekly monthly cycle-level, meaningful deviations not isolated numbers, 6 scenarios stable LOW CHANGE gradual EARLY CHANGE persistent PERSISTENT MULTIMODAL temporary TEMPORARY EVENT sensor failure LOW SENSOR CONFIDENCE recovery RECOVERY TREND
- Core scientific story NOT today's number, it is personal baseline → time series → change → persistence → recovery → context
- Daily, weekly, monthly longitudinal where data supports never fabricate trends
- Personal baseline → time series → change → persistence → recovery → context

## Example

- HR: 70 → 72 → 71 bpm stable baseline LOW CHANGE SIGNAL
- HRV RMSSD: 50 → 48 → 45 ms gradual deviation EARLY CHANGE SIGNAL
- Activity: 40% → 35% → 30% persistent deviation PERSISTENT MULTIMODAL SIGNAL

## Benchmark

- Digital Patient: Forecasting future trajectories evolution physiological state, GNN forecasting clinically relevant endpoints, probabilistic simulations future trajectories
- HDT: Time-series forecasting 7-day future wellness LSTM, weekly/monthly trends anomalies habit impact, what-if simulation
- Heartwood: Weekly summary daily averages vs goals progress rings week-over-week trends, detail views full charts statistics recent records

Our implementation matches: personal baseline → time series → change → persistence → recovery → context, similar forecasting and weekly summary.

## Performance

- Part of core 22.2 ms fast
- Rolling windows incremental, not recompute entire history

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
