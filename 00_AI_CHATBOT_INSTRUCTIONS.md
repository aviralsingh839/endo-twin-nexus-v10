# 🤖 AI CHATBOT INSTRUCTIONS & DEVELOPER BRIEFING
## Project: ENDO-TWIN NEXUS — Cyber-Physical Digital Hormone Twin (V11.0 Final Engineering Hybrid)
### Designed for: CBSE National Science Exhibition 2026–2027 (Senior Category XI–XII)

Welcome, AI Assistant! You have received the complete codebase, architecture, UI designs, and documentation for **ENDO-TWIN NEXUS V11.0**.
This document gives you the exact context, conventions, and architectural roadmaps required to **edit code, redesign interfaces, add clinical modules, and refactor components** without breaking the system.
Always consult [`brain/INDEX.md`](brain/INDEX.md) and [`docs/V11_TECHNICAL_REFERENCE.md`](docs/V11_TECHNICAL_REFERENCE.md) first!

---

## 1. PROJECT OVERVIEW & CORE MISSION
- **What It Is:** An open-source, non-invasive cyber-physical digital hormone twin prototype for longitudinal gynecological and cardiometabolic risk screening (PCOS, Endometriosis, Type 2 Diabetes, POTS/Autonomic Dysregulation, and Thyroid) plus V11 experimental physiological research dynamics. **Research prototype — NOT a medical device.**
- **The Core Problem:** Overcomes multi-year diagnostic delays in female endocrine disorders and the limitation of single snapshot blood draws by continuously monitoring longitudinal downstream physiological biomarkers, post-event recovery time constants ($\tau$), and cross-signal coupling ($\Delta t$).
- **Hardware Integration:** Body-worn ESP32-S3 wearable + Reconciled V2.0 JLCPCB/LCSC PCB (16-pin USB-C `C165948`, MAX30102 `C181449` + 1.8V LDO, DS18B20 1.2mm thermal moat) streaming over `$CP3` USB/Wi-Fi TCP and **40 Hz 29-byte BLE GATT (`ENDO-TWIN-BLE`)** with real MAX30102 peak-detected HR/RR, finger-off zeroing, non-blocking DS18B20, and `NaN` unmeasured lux honesty.
- **Zero Fake Data Policy:** Strict disconnection flatline/dash enforcement, CRC verification, no PPG personal-baseline feedback blending, and `math.isfinite()` guards.

---

## 2. DIRECTORY MAP & SYSTEM COMPONENTS

### 🎨 Desktop Workstations (`desktop/`) — PySide6 / Qt & 100%-Offline Stitch UI
- `desktop/stitch_ui/`: **V11 100%-Offline Stitch Bio-Telemetry Native Desktop Apps** (`app.py`, `backend.py` FastAPI+WS, `static/` — Patient, Doctor, Self-Learning via `./LAUNCH/STITCH_*.sh`).
- `desktop/doctor_app/`: Doctor Clinical Workstation (`main_enhanced.py` with `Cloud Patients` remote tab, `ten_minute_wear_diagnostic.py`, ultrasound viewer).
- `desktop/patient_app/`: Patient Workstation (`main.py`, `disease_branch_views.py`, `ai_upgrade_widgets.py`).
- `desktop/clinical_simulator_widget.py`, `desktop/model_trainer_widget.py`, `desktop/unified_workstation.py`, `desktop/workstation_runtime.py` (`personal_baseline_hr=None`), `desktop/design_system.py`.

### 🧠 Production Core Engine (`src/`) — V11 Research Dynamics, Honest ML & Bio-Math
- `src/research_dynamics/` (**V11 Consolidated 4-Module Package**):
  - `signal_dynamics.py`: ENDO-ECHO recovery precision ($\tau$ CI), ENDO-SYNC lag/coherence/Morlet wavelet/EDI, gap-aware non-stitching, clock drift, IMU bouts.
  - `modeling_validation.py`: ENDO-FORECAST (Kalman, BOCPD, Ridge VAR), Longitudinal DES, ENDO-QUERY VoI, Dual-Precision Acquisition `Controller`, A–H grouped nested CV with Bonferroni contrasts.
  - `storage_and_auth.py` & `workbench.py`: Schema-v2 consent-scoped SQLite `ResearchStore`, PBKDF2-SHA256 `LocalAuth`, ENDO-SENSE lab validator, unified `analyze()` dispatcher.
- `src/evaluation/honest_eval.py`: V11 leakage-free nested 5×5 CV (`SimpleImputer`+`StandardScaler` inside `CalibratedClassifierCV`, per-outer-fold GB tuning, participant-aggregated OOF bootstrap CIs).
- `src/endo_twin/uncertainty/general_uncertainty.py`: Fail-closed auditable LAC split-conformal calibration (`conformal_threshold`, no synthetic intervals).
- `src/disease_modules/`: Honestly named prototypes (`ClassicalMorphologicalUltrasoundPrototype`, `MechanisticHPOAxisODESimulator`, `WeightedClinicalTelemetryFusionEngine`), SHAP `XAIExplainer`, DiCE `CounterfactualRecourseEngine`, `LongitudinalForecaster`.
- `src/disease_branches/`: 5 isolated branches (`pcos_engine.py`, `endometriosis_engine.py`, `diabetes_engine.py`, `autonomic_pots_engine.py`, `thyroid_engine.py`, `isolated_branch_store.py`).
- `src/personal_twin/` & `src/core/`: Welford `PersonalAdaptiveModel` (`math.isfinite()` guarded), NIG Bayesian calibration, Tab 5 Cloud Login onboarding.
- `src/serial_io/`: `$CP3` `packet_parser.py`, `ble_reader.py` (29-byte & 24-byte `NexusPacket`, `NaN` lux honesty), `arduino_reader.py`, `network_reader.py`.

### ☁️ Cloud Sync, Mobile (`android/`) & Showcase Web (`showcase/`, `website/`)
- `cloud_sync_server/`: Isolated zero-dependency Python + SQLite Cloud Sync & Server-Compute backend (`app.py`, `doctor_cloud_widget.py`, `pc_cloud_portal.py`, live on Render).
- `android/patient/` & `android/doctor/`: Native Kotlin + Jetpack Compose apps (Velvet Lavender Dark / Pastel Light, 5 branches, 40 Hz BLE GATT, FHIR R4, Gemini chat, Cloud Sync, zero fake data).
- `showcase/`: Interactive Lavender showcase website with Vercel serverless Gemini `/api/chat` proxy + 10K-QA offline TF-IDF fallback (`chatbot_model.js`).
- `website/`: Local-first Patient Web Portal.

### ⚡ Embedded Firmware & PCB (`hardware/`)
- `hardware/esp32s3/endo_twin_wearable_ble/` (40 Hz 29-byte BLE GATT) & `hardware/esp32s3/endo_twin_wearable/` (`$CP3` USB/Wi-Fi TCP).
- `hardware/pcb/`: Reconciled V2.0 Gerbers (`ENDO_TWIN_NEXUS_PCB_GERBERS.zip`), `BOM_LCSC_JLCPCB.csv`, `CIRCUIT_NETLIST.net`, `SCHEMATIC_DESIGN_GUIDE.md`, `ENCLOSURE_3D_PRINTING_SPECS.md`.

### 📚 Comprehensive Documentation (`docs/`)
- `docs/THE_COMPLETE_ENDO_TWIN_NEXUS_BOOK_FOR_PCB_STUDENTS.md`: 30-chapter PCB master textbook.
- `docs/cbse_exhibition_2026_2027/02_CBSE_INVESTIGATORY_PROJECT_REPORT.md`: Official 13-chapter CBSE Senior Project File.
- `docs/cbse_exhibition_2026_2027/03_RESEARCH_PAPER_ENDO_TWIN_NEXUS.md`: Formal scientific research paper.
- `docs/UI_DESIGN_SYSTEM.md`, `docs/19_UI_UX_DESIGN.md`, `docs/UI_V9_FRONTEND.md`: Complete UI design system and component catalogs.

---

## 3. GUIDELINES FOR THE AI CHATBOT (EDITING & DESIGNING)

When the user asks you to perform tasks, follow these strict principles:

1. **Preserve Mathematical & Clinical Rigor:**
   - Do NOT simplify biological ODEs into trivial random numbers.
   - Maintain Welford's algorithm formulation for streaming statistics.
   - Respect Rotterdam 2023 diagnostic criteria and #Enzian staging rules.
   - Maintain the Zero Fake Data policy: do not inject synthetic bypasses that disable sensor checksums.

2. **UI & UX Design Guidelines (PySide6 & Web):**
   - **Color Palette:**
     - Primary Background: `#0B0F19` (Deep Obsidian / Midnight Navy)
     - Secondary Surface: `#161F30` (Card Background)
     - Accent Primary: `#00E5FF` (Cyan / Bio-Telemetry Glow)
     - Accent Secondary: `#7C4DFF` (Deep Purple / Neural Accent)
     - Clinical Positive / Normal: `#00E676` (Neon Mint)
     - Clinical Warning / Sub-acute: `#FFB300` (Amber)
     - Clinical Critical / Alarm: `#FF1744` (Crimson)
     - Text Primary: `#FFFFFF` | Text Muted: `#94A3B8`
   - **Typography:** Sans-serif (Inter, Segoe UI, Roboto, SF Pro). Monospace for telemetry values and formulas.
   - **Styling:** In PySide6, use external or cleanly structured QSS sheets. Always provide smooth high-DPI scaling and responsive layout sizing.

3. **Code Quality & Architecture:**
   - Write clean, modular, and type-annotated Python (PEP 8) and Kotlin code.
   - Preserve existing docstrings, clinical citations, and parameter definitions.
   - Keep local privacy (DPDP Act 2023 / HIPAA compliant) — all processing is edge-first and offline-capable.
   - When introducing new features, ensure corresponding unit tests are added or updated in `tests/`.

---

## 4. HOW TO RUN & TEST
- **Launch Unified Desktop Workstation:** `./START.sh` or `python3 desktop/unified_workstation.py`
- **Run Full Automated Test Suite:** `pytest` or `pytest tests/`
- **Launch Model Training Studio:** `python3 desktop/model_trainer_app.py`
- **Launch Patient Web Portal:** Open `website/index.html` in any modern browser.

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
