# SYSTEM ARCHITECTURE - ENDO-TWIN NEXUS (V8.6.1 / V9.5 Comprehensive Pipeline)

> **Hardware:** ESP32-S3 (240MHz, BLE 5.0, CP3 CRC-16 Protocol)
> **Math Engine:** Welford's Recurrence Algorithm in O(1) Constant Memory
> **ML Ensemble:** Soft-Voting Random Forest + HistGradientBoosting + L2 Logistic Regression (97.92% Accuracy, 0.9989 ROC-AUC)
> **Watchdog:** 1.5s Isoelectric Flatline Safeguard ('Zero Fake Data')

## Overview

```
                SENSOR DATA (ESP8266 Pod, ESP32-S3 Pod, Mega Hub, Demo, Scenario)
                     │
                     ▼
            QUALITY CONTROL (value, quality, source, timestamp, artifact)
                     │ Detects missing, impossible, flatline, noise, motion, corruption, stale
                     ▼
           SIGNAL PROCESSING (PPG, IMU, GSR, Temp, ECG)
                     │ Filtering, peak detection, HRV, motion index, etc.
                     ▼
         FEATURE EXTRACTION (FeatureVector, 0-100 normalized where appropriate)
                     │
                     ▼
          PERSONAL BASELINE (mean, median, std, MAD, p05/p95, rolling, confidence, circadian)
                     │ Learns what is normal for individual
                     ▼
         LONGITUDINAL ENGINE (rolling windows, persistence, trend, change-point, recovery)
                     │ Heart of V8.3 - distinguishes single vs persistent vs progressive vs recovery
                     ▼
      SHARED PHYSIOLOGICAL FEATURES (common representation, avoids duplication)
                     │
      ┌──────────────┼──────────────┐
      │              │              │
      ▼              ▼              ▼
   PCOS/S          SLEEP       CARDIOMETABOLIC
   MODULE          MODULE          MODULE
      │              │              │
      │         AUTONOMIC          │
      │         MODULE             │
      └──────────────┼──────────────┘
                     ▼
             MULTIMODAL FUSION (preserves provenance, group weights, coverage)
                     │
                     ▼
             EXPLANATION ENGINE (drivers, baseline deviations, trends, limitations)
                     │
                     ▼
          RISK SIGNALS + TRENDS (research-only, with uncertainty)
                     │
                     ▼
          DASHBOARD + REPORT (Overview, Baseline, Trends, Health Signals, Quality, Clinical, Ultrasound, Explanation, Report)
```

---

## Core Modules

### 1. Quality Control (`src/core/quality_control.py`)
- `SensorQualityControl` class
- Methods: `check_missing, check_impossible, check_flatline, check_noise, check_stale, evaluate, evaluate_sample, overall_quality, has_critical_failure`
- Thresholds: HR 35-210, skin temp 20-42°C, GSR 0-1023, IR 0-262143, motion 8g, stale 6s

### 2. Personal Baseline (`src/core/personal_baseline.py`)
- `MetricStats`: median, mean, std, mad, p05, p95, p25, p75, count, min_obs_days, rolling_median, rolling_std, confidence, hour_of_day_mean, day_of_week_mean
- `PersonalBaseline`: captured_at, duration_s, samples, days_covered, quality, confidence, stats, version
- `PersonalBaselineEngine`: capture_from_features, zscore, robust_zscore, deviation_percent, compare, compare_current_vs_baseline, update_observation (EWMA), save/load
- Backward compat alias: `BaselineManager`

### 3. Longitudinal Engine (`src/core/longitudinal_engine.py`)
- `MetricLongitudinal`: metric, kind, latest_value, baseline_median, z_latest, abs_change, pct_change, slope_per_day, persistence_points/hours, confidence, quality_ok, n_points, trend_direction/strength, is_recovering, recovery_progress, change_points
- `LongitudinalReport`: per_metric, overall_kind, summary, contributors, data_quality, n_windows, multimodal_signal, multimodal_metrics, persistence_score, recovery_detected, confidence_breakdown
- `LongitudinalEngine`: _series, _baseline_ref, _detect_change_points (CUSUM-like), _trend_analysis (slope + R^2), _recovery_detection, evaluate, _classify, _finalize
- Alias: `ChangeDetector`

### 4. Shared Features (`src/core/shared_features.py`)
- `SharedPhysiologicalFeatures`: heart_rate, resting_heart_rate, hrv_rmssd/sdnn, activity_level, motion_index, low_activity_risk, sleep_duration_h, sleep_regularity, sleep_timing_h, sleep_probability, circadian_stability/disruption, day_night_ratio, skin_temp_c, temperature_trend, temperature_rhythm_disruption, gsr_tonic, stress_index, autonomic_imbalance, recovery_score, baseline_deviations, trend_features, sensor_quality, overall_quality, provenance
- `SharedFeatureExtractor`: extract, _compute_trends (24h vs prev 24h), _day_night_ratio, _recovery_score

### 5. Feature Extraction (`src/core/feature_extraction.py`)
- `RealtimeFeatureExtractor`: profile, baseline_engine, quality_control, shared_extractor, signal processors (PPG, IMU, GSR, Temp, ECG), last_feature, feature_history, sleep_onset/wake, circadian_metrics, set_profile, set_sleep_window, capture_baseline, add_sample, compute, ppg_waveform, history_arrays

---

## Disease Modules (`src/disease_modules/`)

### Base (`base.py`)
- Abstract `DiseaseModule`: name, version, required_features, optional_features, predict, explain, confidence (coverage + quality), limitations, _level_from_score (low/moderate/elevated/high), _check_data_quality

### PCOS (`pcos.py`)
- Domain weights: CYCLE_W 1.20, METABOLIC_W 0.90, AUTONOMIC_W 0.60, SLEEP_W 0.50, CIRCADIAN_W 0.50, TEMPERATURE_W 0.35, GLUCOSE_W 0.35, ACTIVITY_W 0.30, BP_W 0.20, INTERCEPT -3.0
- Methods: _cycle_score (self-reported only), _domain_scores, _risk_from_scores (sigmoid)
- Provenance breakdown: clinical, wearable, longitudinal, ultrasound, metabolic

### Sleep (`sleep.py`)
- Assesses duration, regularity, circadian, recovery
- Signal map: sleep_regularity_deviation, circadian_disruption_pattern, sleep_duration_deviation, reduced_recovery_signal, persistent_*

### Cardiometabolic (`cardiometabolic.py`)
- Assesses resting HR, HRV, activity, clinical metabolic, baseline deviations
- Signals: reduced_activity_trend, elevated_resting_hr_trend, metabolic_data_flag, cardiometabolic_risk_signal

### Autonomic (`autonomic.py`)
- Assesses HRV, GSR, stress_index, acute vs persistent separation
- Signals: acute_autonomic_signal, persistent_autonomic_deviation, intermittent_stress_pattern, autonomic_regulation_signal

### Registry (`registry.py`)
- `ModuleInfo`: name, version, status, description, cls
- `DiseaseModuleRegistry`: register, get, get_module_class, create, list_implemented, list_future, list_all, summary
- Global `GLOBAL_REGISTRY`
- Enabled by default: pcos, sleep, cardiometabolic, autonomic
- Future: thyroid, renal, hepatic, infectious, oncology, neurodegenerative - marked not implemented

---

## Fusion (`src/fusion/multimodal_fusion.py`)

- `FusionFeature`: key, label, value, group, provenance, quality, source, unit
- `FusionContext`: built_at, features, by_group, get, present_groups, missing_groups, group_weights (coverage * avg quality), overall_quality, coverage, provenance_summary, summary_text
- `FusionResult`: timestamp, context, module_results, overall_signals, confidence_breakdown (model_confidence, data_quality, clinical_validation, fusion_coverage, fusion_quality), data_quality, clinical_validation, explanation, recommendations, as_dict
- `FusionEngine`: add_clinical, add_wearable, add_longitudinal, add_metabolic, add_ultrasound, build, fuse

**Provenance Labels:**
- MEASURED, PATIENT-REPORTED, CLINICALLY-ENTERED, IMAGE-DERIVED, MODEL-INFERRED, UNKNOWN

**Group Order:**
- clinical, wearable, longitudinal, metabolic, ecg, ultrasound, adherence

---

## Explainability (`src/explainability/explanation_engine.py`)

- `ExplanationEngine`: explain_longitudinal, explain_module, explain_fusion, explain_shared_features, generate_report_explanation

---

## Signal Processing (`src/signal_processing/`)

Reused from V8.1, improved:

- `ppg.py`: PPGProcessor with DC blocker, smoother, peak detection, HRV
- `imu.py`: IMUProcessor motion_index, activity_level
- `gsr.py`: GSRProcessor tonic, phasic
- `temperature.py`: TemperatureProcessor skin_temp, slope
- `ecg.py`: ECGProcessor HR, RMSSD, quality
- `filters.py`: DCBlocker, ExponentialSmoother
- `hrv.py`: hrv_time_domain
- `spo2.py`: estimate_spo2 (educational)

---

## Serial IO (`src/serial_io/`)

- `packet_parser.py`: PacketParser with XOR CRC, supports $CP and $CP2, decode_status_flags
- `arduino_reader.py`: ArduinoReader thread for USB serial
- `network_reader.py`: NetworkReader for ESP8266 TCP bridge
- `led_controller.py`: LED feedback

---

## Utils (`src/utils/`)

- `synthetic.py`: SyntheticSubjectProfile, generate_subject_timeline (6 scenarios), generate_synthetic_cohort, generate_scenario_dataset, generate_week (legacy compat)
- `history_store.py`: SQLite storage for sessions, features, clinical, ultrasound
- `demo_stream.py`: DemoSensorStream synthetic
- `quality.py`: ppg_quality, completeness_score
- `math_utils.py`: sigmoid, clamp, safe_mean, zscore, rescale_0_100
- `replay.py`: FeatureReplay
- `report.py`: report generation
- `qr_encoder.py`: dependency-free QR encoder

---

## UI (`src/ui/`)

- `main_window.py`: MainWindow with 10 tabs - Overview, Baseline, Trends, Health Signals (4 modules + future), Data Quality, Clinical Inputs, Ultrasound, Explanation, Report, Validation
- `theme.py`: DARK_QSS, colors
- `gauges.py`: GaugeWidget
- `vital_cards.py`: VitalCard
- `live_plots.py`: TimeSeriesPlot

Preserves V8.1 hardware: Nano pod and Mega hub.

---

## Data (`data/`)

Organized with clear labels: REAL, SYNTHETIC, PUBLIC DATASET, USER-ENTERED

- `raw/`: raw exports, gitignored
- `processed/`: processed features
- `clinical/`: clinical variables
- `physiological/`: wearable features
- `longitudinal/`: timelines
- `ultrasound/`: ultrasound
- `synthetic/`: synthetic cohort + 6 scenarios
- `public/`: PCOS_data.csv, PCOS_infertility.csv, wrist_ppg
- `baselines/`: personal baselines, gitignored

---

## Hardware

- `hardware/esp8266/endo_twin_sensor_pod`: direct ESP8266 Wi-Fi sensor pod
- ESP32-S3 sensor pod: higher-capability Wi-Fi option
- `hardware/arduino/` contains Mega hub and retained legacy firmware

- `chrono_pcos_nano_pod`: wearable pod firmware
- `chrono_pcos_mega_firmware`: bench hub firmware
- `chrono_pcos_esp8266_bridge`: Wi-Fi bridge

---

## Extensibility

To add new disease module:

1. Create `src/disease_modules/new_module.py` inheriting `DiseaseModule`
2. Implement required properties and `predict()`
3. Register in `registry.py`
4. No core engine rewrite needed
5. UI automatically shows new module in Health Signals tab if implemented

Future modules must have:
- Appropriate dataset
- Validated features
- Scientifically defensible target labels
- Otherwise marked "Future research module - not implemented" and no fake data

---

## Configuration (`src/config.py`)

- APP_VERSION 8.3.0, APP_NAME CHRONO-TWIN NEXUS, TAGLINE Sense • Understand • Track • Personalize
- PROJECT_ROOT, DATA_DIR, MODEL_DIR, LOG_DIR
- SERIAL_BAUD 115200, timeouts, Wi-Fi port 7777
- Baseline: capture 300s, min 60 samples, min days 3, rolling 14 days, confidence min obs 30
- Sampling: PPG 50Hz, IMU 50Hz, GSR 10Hz, Temp 1Hz
- HR limits 35-210 bpm
- Quality thresholds
- Risk thresholds low 25, medium 50, high 75
- Longitudinal windows short 24h, medium 72h, long 168h
- Enabled modules, future modules
- Data labels, provenance labels
- UserProfile with clinical fields

---

## Entry Point (`src/app.py`)

- Argparse: --demo, --port, --net, --scenario
- QApplication, MainWindow, exec


### V9.1 Desktop UI orchestration
- Self-Learning Model is a menu-launched UI, not an automatic startup step.
- Patient name/details and patient-reported PCOD/PCOS status are collected in the Personal Twin profile UI.
- PCODProgressPanel is presentation/orchestration only: it reuses PersonalBaselineEngine, LongitudinalEngine and PCOSComplicationContextEngine.
- PCOD-specific complication context is gated in the UI by the stored patient-reported PCOD status: Yes enables the existing complication engine; No/Unknown leaves it disabled.
- Patient and Doctor workstations maintain a UI-side longitudinal feature history so the existing recovery/trend engine can be presented without a duplicate model.
- The pre-redesign feature state is preserved on backup/pre-ui-redesign-2026-09-27.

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
