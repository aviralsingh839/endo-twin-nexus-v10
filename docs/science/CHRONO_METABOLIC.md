# CHRONO-METABOLIC FINGERPRINTING - ENDO-TWIN V8.3+

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Preserve Original Concept

Domains:

Circadian:
- sleep timing
- activity timing
- temperature rhythm
- regularity

Autonomic:
- HR
- HRV
- recovery
- stress-response indicators

Metabolic context:
- glucose where available
- activity
- sleep
- temperature
- clinical observations

Coordination:
Analyze temporal relationships between these dimensions.

Clearly identify: OBSERVED, DERIVED, MODEL-INFERRED, EXPERIMENTAL

## Implementation

- disease_models/chrono_pcos/chrono_metabolic/pcos_chrono_metabolic.py, src/core/chrono_metabolic (if exists), docs/08_CHRONO_METABOLIC.md
- Combines circadian autonomic variability activity temp metabolic longitudinal into fingerprint with provenance explainability
- Distinguishes established/derived/experimental/ML/clinical, explainability
- Experimental research not diagnosis

## Example

- Circadian: moderate disruption experimental_research q=0.9 explainability HR/HRV circadian variation
- Autonomic: moderate dysregulation derived_feature q=0.9 explainability RMSSD parasympathetic
- Metabolic: experimental signal experimental_research q=0.8 limitations not clinical metabolic measurement
- Fingerprint: Version 8.3+ components circadian_rhythm experimental_research q=0.9 autonomic_regulation derived_feature q=0.9 metabolic_signal experimental_research q=0.8 provenance V8.3+ chrono-metabolic engine distinguishes established/derived/experimental/ML/clinical disclaimer Research / experimental chrono-metabolic fingerprint - not a medical diagnosis requires clinical evaluation

## Benchmark

- Digital Patient: Graph representation nodes tissues/pathways → GNN forecasting endpoints, graph representation solves multiscale modelling with AI
- HDT: Multimodal sensing physiological/context fusion, emotion+context+behavior fusion, lab+wearable+lifestyle fusion
- Our: Circadian + autonomic + variability + activity + temp + metabolic + longitudinal → fingerprint with provenance explainability - matches multimodal fusion

## Safety

- Experimental research not diagnosis
- Clearly distinguish OBSERVED DERIVED MODEL-INFERRED EXPERIMENTAL
- Do not turn hypotheses into established medical claims
- Disclaimer: Research / experimental chrono-metabolic fingerprint - not a medical diagnosis requires clinical evaluation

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
