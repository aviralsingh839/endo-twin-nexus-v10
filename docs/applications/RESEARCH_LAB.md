# RESEARCH LAB APP

Date: 2026-09-19
Version: 8.3+
Status: IMPLEMENTED

## Purpose

Research experimentation, model training, validation, benchmarking, signal processing experimentation, dataset exploration.

Not clinical, research only.

## Architecture

- apps/research_lab/ (if exists) + science/ + scripts/
- PySide6 scientific core NumPy Pandas PySerial scikit-learn
- START.sh option 4 Research Lab, option 5 Diagnostics

## Features

- Data loading: PhysioNet Wrist PPG During Exercise 19 rec 8 subj 903 windows, PCOS_data_without_infertility.xlsx 541 rows, synthetic 10 subjects 30 days 6 scenarios 60 days wrist_ppg SYNTHETIC clearly labelled
- Signal processing experimentation: filtering artifact handling HR HRV quality
- Feature extraction: tsfresh automatic extraction 100s features controlled selection NOT production per reference audit
- Baseline modelling: rolling robust mean/median MAD confidence drift missingness time-of-day
- Longitudinal modelling: hourly daily weekly monthly cycle 6 scenarios
- Model training: pcos_risk_model 17M CalibratedCV VotingClassifier 37 feats 541 rows ROC 0.9594, ppg_quality_model 5.1M 15 feats ROC 0.624 honest low
- Model registry: name version input data quality confidence features limitations status EXPERIMENTAL RESEARCH VALIDATION_PENDING DEMO RETIRED
- Validation: patient-level split GroupKFold dedup no leakage
- Explainability: SHAP real only feature importance
- Uncertainty: confidence quality provenance visible
- Provenance: MEASURED CLINICAL_ENTRY DERIVED IMAGE_DERIVED MODEL_INFERRED DEMO SIMULATED UNKNOWN
- Ultrasound: preprocessing segmentation augmentation MONAI UNETR VISTA-3D, viewer UX OHIF, conceptually 3D Slicer
- Benchmarking: NeuroKit2 simulate testing, WFDB PhysioNet loading, PyPhysio caching workflows, tsfresh feature discovery controlled, PyHealth lightweight runtime, MONAI ultrasound preprocessing segmentation, MLflow experiment tracking versioning lineage, DVC dataset versioning lineage reproducible pipelines
- Performance benchmarking: real measurements not fabricated

## Datasets

- PCOS_data_without_infertility.xlsx 541 rows clinical lab values
- Wrist PPG During Exercise 19 recordings 8 subjects 903 windows usable_rate 0.3477
- Synthetic 10 subjects 30 days 6 scenarios 60 days wrist_ppg SYNTHETIC clearly labelled never label synthetic as clinical never mix REAL/SYNTHETIC silently never fabricate patient records

## Testing

- tests/test_research_lab.py (if exists): data loading signal processing feature extraction baseline longitudinal model loading inference
- tests/test_performance.py: Real benchmarks 267.9ms import 61.6ms DB 2.1ms patient 0.1ms search 2386ms model load bottleneck 0.3ms deterministic 993.5ms real 22.2ms dashboard
- scripts/diagnostics/project_health.sh: PASS 14 WARN 2 FAIL 0 evidence-based

## Benchmark References

- NeuroKit2: BENCHMARK ONLY simulate testing
- WFDB: ADOPT Research Lab PhysioNet Wrist PPG 19 recordings 903 windows
- PyPhysio: ADOPT caching workflows performance
- HRVAnalysis: BENCHMARK ONLY
- tsfresh: ADOPT Research Lab feature discovery controlled
- PyHealth: ADOPT Research Lab lightweight runtime
- MONAI: ADOPT ultrasound preprocessing segmentation UNETR
- MONAI Deploy: ADAPT DAGs lightweight
- OHIF: ADOPT viewer UX professional
- 3D Slicer: ADOPT conceptually Research Lab
- MLflow: ADAPT experiment tracking versioning lineage Research Lab no bloat
- DVC: ADAPT dataset versioning lineage reproducible pipelines
- Synthea: ADOPT synthetic populations SYNTHETIC/DEMO/SIMULATED stress testing
- Open mHealth: ADOPT standardized schemas prevent arbitrary formats
- Health Samples: ADOPT Health Connect official patterns prefer existing data
- Gadgetbridge: BENCHMARK ONLY GPL architectural study vendor independence

License compliance: MIT NeuroKit2 WFDB tsfresh Health Samples Open mHealth Synthea permissive attribution, Apache-2.0 MONAI Deploy MLflow DVC permissive, GPL-3.0 Gadgetbridge reimplement independently own ENDO-TWIN identity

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
