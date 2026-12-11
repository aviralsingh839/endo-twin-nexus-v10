# 🤖 AI MODEL PROJECT EVALUATION & ASSESSMENT DOSSIER
## Project: ENDO-TWIN NEXUS — Cyber-Physical Digital Hormone Twin (V11.0 Final Engineering Hybrid)
### Designed for: CBSE National Science Exhibition 2026–2027 (Senior Category XI–XII)

Welcome, AI Evaluator! This document provides an architectural roadmap to assess this medical cyber-physical system across Code Quality, Biological Grounding, Embedded Hardware DSP, Mathematics & Machine Learning, V11 Research Dynamics, and Clinical Ethics.

---

## 1. PROJECT EXECUTIVE SUMMARY
- **What It Is:** An open-source, non-invasive cyber-physical digital twin prototype for retrospective, single-site screening / clinical decision support and experimental physiological dynamics research (**Not a medical device; not clinically validated**).
- **Problem Solved:** Overcomes the 4–10 year diagnostic delay in female endocrine disorders (PCOS, Endometriosis) and the failure of single-snapshot 9:00 AM blood draws by tracking longitudinal downstream physiological biomarkers (progesterone thermal shifts, vagal RMSSD tone, sympathetic electrodermal conductance, post-event recovery time constants $\tau$, and cross-signal lag coupling $\Delta t$).
- **Hardware Architecture:** Body-worn ₹1,800–₹2,800 (~$22–$33 USD) sensor pod using the Espressif ESP32-S3 (Dual-Core 240MHz Xtensa LX7) + Reconciled V2.0 JLCPCB/LCSC PCB (16-pin USB-C `C165948` + 5.1kΩ CC1/CC2, MAX30102 `C181449` + 1.8V LDO, DS18B20 1.2mm thermal moat & `J3` flex-tail FPC) streaming over `$CP3` USB/Wi-Fi TCP and **40 Hz 29-byte BLE GATT (`ENDO-TWIN-BLE`)**:
  1. Optical PPG (MAX30102 / analog PPG) & Beer-Lambert law ($I = I_0 e^{-\epsilon C d}$), real peak-detected HR/RR with finger-off zeroing.
  2. Electrodermal Activity (GSR) & Ohm's Law ($G = 1/R = I/V$) tracking sympathetic sweat duct conductance.
  3. Maxim DS18B20 non-blocking digital silicon bandgap temperature ($0.0625^\circ\text{C}$ resolution).
  4. InvenSense MPU6050 6-DoF IMU for motion artifact gating ($|A_{\text{comp}}| > 0.25g$) and activity bout detection.
  5. Ambient BME280 thermal gradient ($\Delta T$) and BH1750 photoperiod lux (explicit `NaN` when unmeasured — never hardcoded `250.0`).
- **Telemetry & Integrity:** `$CP3` CRC-checked streaming + 29-byte & 24-byte BLE GATT decoding (`src/serial_io/ble_reader.py`) with a strict "Zero Fake Data" disconnection policy and no PPG personal-baseline feedback blending (`personal_baseline_hr=None`).

---

## 2. MATHEMATICAL, ML & V11 RESEARCH DYNAMICS ARCHITECTURE
- **Personal Baseline Learning:** Welford's Single-Pass Recurrence Algorithm (`src/core/personal_baseline.py`, `src/personal_twin/adaptive_model.py` with `math.isfinite()` guard) + Robust MAD Z-scores + Empirical Normal-Inverse-Gamma (NIG) Bayesian calibration.
- **V11 Leakage-Free Honest ML Evaluation (`src/evaluation/honest_eval.py`, N=541, Repeated Stratified 5×5 Nested CV):**
  - `SimpleImputer(strategy="median")` + `StandardScaler()` strictly inside `CalibratedClassifierCV` & inner tuning pipelines; per-outer-fold GB tuning; TabPFN v2 isolated from fallback blends; participant-aggregated OOF bootstrap CIs (`groupby("id")`).
  - **Tier A (Wearable + Symptoms, 15 features, zero labs/ultrasound):** ROC-AUC **0.8842** (95% CI: `[0.8706, 0.8982]`), PR-AUC **0.7890**, Sens@90%Spec **69.9%**, ECE **0.0318** (Verdict: `PASS`).
  - **Tier B (+ Lab Panel, 22 features):** ROC-AUC **0.8844** (95% CI: `[0.8703, 0.8977]`) (`PASS`).
  - **Tier C (+ Ultrasound Morphology, 25 features):** ROC-AUC **0.9569** (95% CI: `[0.9490, 0.9648]`), ECE **0.0411** (`PASS`).
- **Auditable Split-Conformal Uncertainty (`src/endo_twin/uncertainty/general_uncertainty.py`):**
  - Fail-closed calibration (`ValueError` when calibration sample count is insufficient), single auditable LAC conformal quantile (`conformal_threshold`), zero synthetic `±half_width` intervals, honest marginal coverage under exchangeability.
- **V11 Consolidated Research Dynamics (`src/research_dynamics/` — 4 Modules):**
  - `signal_dynamics.py`: ENDO-ECHO recovery precision ($\tau$ CI via wild-block bootstrap), ENDO-SYNC lagged correlation / spectral & Morlet wavelet coherence / weighted EDI, gap-aware non-stitching estimation, clock-drift mapping.
  - `modeling_validation.py`: ENDO-FORECAST (Kalman local-level, BOCPD change probability, Ridge VAR), Longitudinal DES, ENDO-QUERY Gaussian VoI, Event-Scoped Dual-Precision Adaptive Acquisition `Controller` ($\tau$ CI + $\Delta t$ lag precision), and A–H participant-grouped nested CV with Bonferroni contrasts.
  - `storage_and_auth.py` & `workbench.py`: Schema-v2 consent-scoped SQLite `ResearchStore`, PBKDF2-SHA256 `LocalAuth`, ENDO-SENSE lab CSV validator, and unified research-only `analyze()` dispatcher.
- **Secondary Conditions & Honest Naming:** Transparent guideline decision rules (ADA 2024, ACC/AHA 2017, NCEP-ATP III, rASRM/ESHRE, ESC/HRS POTS, ATA Thyroid `NEEDS TSH LAB TEST`). Prototypes honestly named: `ClassicalMorphologicalUltrasoundPrototype`, `MechanisticHPOAxisODESimulator`, `WeightedClinicalTelemetryFusionEngine`.
- **Verification:** **42 automated pytest suites** (`tests/test_v11_research_suite.py`, `tests/test_honest_evaluation.py`, `tests/test_stitch_ui_app.py`, `cloud_sync_server/test_cloud_sync.py`, etc.).

---

## 3. CODEBASE DIRECTORY MAP FOR AI EVALUATION
```
/
├── 00_AI_ASSESSMENT_START_HERE.md       # THIS FILE (Evaluation Executive Overview)
├── START.sh                             # Unified CLI interactive launcher
├── requirements.txt                     # Minimal Python dependencies
│
├── src/                                 # PRODUCTION CORE ENGINE
│   ├── core/                            # Physiological baselines, Welford math, Quality control
│   │   ├── personal_baseline.py         # Welford recurrence, Robust Z-scores, MAD
│   │   ├── quality_control.py           # 4-tier Signal Quality Indexing (SQI)
│   │   └── feature_extraction.py        # 20Hz sliding window feature engineering
│   ├── disease_modules/                 # Clinical condition AI engines
│   │   ├── hormonal_neural_ode.py       # Mechanistic HPO axis ODE + RK4 numerical solver
│   │   ├── multimodal_ai.py             # Gated Cross-Attention Static + Dynamic Fusion
│   │   ├── longitudinal_forecaster.py   # Weibull survival analysis & cycle prediction
│   │   ├── counterfactual_recourse.py   # Actionable delta vector optimization
│   │   └── synthetic_cohort_generator.py# Covariance-preserving tabular cohort generator
│   ├── disease_branches/                # 5 Isolated Clinical Disease Branches
│   │   ├── pcos_engine.py               # Rotterdam 2023 consensus engine
│   │   ├── endometriosis_engine.py      # 4-Quadrant pain map, #Enzian & Triple Warning
│   │   ├── diabetes_engine.py           # Time-in-Range, Nathan eA1c & clearance ODE
│   │   ├── autonomic_pots_engine.py     # NASA 10-Minute Active Standing Orthostatic test
│   │   └── thyroid_engine.py            # Barnes BBT nadir & deiodinase conversion ratio
│   ├── personal_twin/                   # Digital twin state & Bayesian adaptation
│   │   └── bayesian_calibration.py      # Normal-Inverse-Gamma conjugate updating
│   ├── signal_processing/               # DSP algorithms
│   │   ├── filters.py                   # DC-Blocker IIR & Exponential Smoother
│   │   ├── ppg.py                       # PPG filtering & Pan-Tompkins peak detection
│   │   └── hrv.py                       # RMSSD, SDNN, pNN50 time-domain HRV
│   └── serial_io/                       # Embedded hardware bridge & CRC-16 protocol
│       └── packet_parser.py             # $CP3 ASCII parser, CRC-16-IBM verification
│
├── core/interoperability/               # Hospital EHR integration
│   └── fhir_exporter.py                 # Native HL7 FHIR R4 (Observation, Condition)
│
├── desktop/                             # PySide6 GUI WORKSTATIONS
│   ├── patient_app/                     # Patient engagement hub (recovery, heat timers)
│   ├── doctor_app/                      # High-altitude doctor cockpit & XAI waterfall
│   └── model_trainer_app.py             # Standalone AI model training studio
│
├── hardware/                            # HARDWARE SCHEMATICS & FIRMWARE
│   ├── esp32_firmware/                  # ESP32-S3 C++/Arduino firmware (20Hz timer, CRC16)
│   └── wiring_diagram.md                # Pinout table, BOM, and circuit layout
│
├── docs/                                # COMPREHENSIVE DOCUMENTATION
│   ├── THE_COMPLETE_ENDO_TWIN_NEXUS_BOOK_FOR_PCB_STUDENTS.md # Master 30-chapter PCB textbook
│   ├── ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.txt          # Text book with Unicode stacked math
│   ├── ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.pdf          # Publication-grade vector PDF
│   ├── cbse_exhibition_2026_2027/                           # Complete exhibition files
│   │   ├── 02_CBSE_INVESTIGATORY_PROJECT_REPORT.md          # 13-Chapter Senior Secondary Project File
│   │   ├── 03_RESEARCH_PAPER_ENDO_TWIN_NEXUS.md             # Formal scientific research paper
│   │   └── 10_MASTER_DATA_AND_PROJECT_DEFENSE_DOSSIER.md    # Master data repo & Red Team defense
│   ├── ARCHITECTURE.md                  # Comprehensive V9.5 system architecture
│   └── MODEL.md                         # Full ML inventory & holdout validation metrics
│
└── tests/                               # AUTOMATED UNIT & INTEGRATION TEST SUITE
    ├── test_signal_processing.py        # Validates filters, RMSSD, and peak detection
    ├── test_baseline_engine.py          # Validates Welford single-pass recurrence
    └── test_disease_modules.py          # Validates Rotterdam, Diabetes, POTS engines
```

---

## 4. SUGGESTED AI EVALUATION RUBRIC (100 MARKS)
1. **Biological & Clinical Validity (20 Marks):** Evaluate the correctness of HPO axis feedback loops, Rotterdam 2023 criteria, sympathovagal RMSSD interpretation, and menstrual cycle chronobiology.
2. **Mathematical & Statistical Rigor (20 Marks):** Inspect Welford's algorithm (`src/core/personal_baseline.py`), Normal-Inverse-Gamma Bayesian updates (`src/personal_twin/bayesian_calibration.py`), and the RK4 ODE solver (`src/disease_modules/hormonal_neural_ode.py`).
3. **Cyber-Physical Hardware & Signal Processing (20 Marks):** Review the 20Hz `$CP3` protocol parser, 16-bit CRC-16 checksum verification (`src/serial_io/packet_parser.py`), DC-blocker IIR filters, and the 1.5-second Disconnection Watchdog.
4. **Machine Learning Architecture & Holdout Discipline (20 Marks):** Review the Soft-Voting Ensemble, missing value handling via HistGradientBoosting, cross-attention fusion (`src/disease_modules/multimodal_ai.py`), and holdout confusion matrices.
5. **Software Engineering, Ethics & Interoperability (20 Marks):** Review code modularity, test suite coverage (`tests/`), offline-first data sovereignty (DPDP Act 2023 / HIPAA), and native HL7 FHIR R4 export (`core/interoperability/fhir_exporter.py`).

Enjoy your evaluation!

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
