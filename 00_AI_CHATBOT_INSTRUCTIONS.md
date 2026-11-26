# 🤖 AI CHATBOT INSTRUCTIONS & DEVELOPER BRIEFING
## Project: ENDO-TWIN NEXUS — Cyber-Physical Digital Hormone Twin (V8.6.1 / V9.5)
### Designed for: CBSE National Science Exhibition 2026–2027 (Senior Category XI–XII)

Welcome, AI Assistant! You have received the complete codebase, architecture, UI designs, and documentation for **ENDO-TWIN NEXUS**.
This document gives you the exact context, conventions, and architectural roadmaps required to **edit code, redesign interfaces, add clinical modules, and refactor components** without breaking the system.

---

## 1. PROJECT OVERVIEW & CORE MISSION
- **What It Is:** The world's first open-source, non-invasive cyber-physical digital hormone twin for longitudinal gynecological and cardiometabolic risk screening (PCOS, Endometriosis, Type 2 Diabetes, POTS/Autonomic Dysregulation, and Subclinical Hypothyroidism).
- **The Core Problem:** Overcomes the 7–10 year diagnostic delay in female endocrine disorders and the limitation of single snapshot blood draws by continuously monitoring longitudinal downstream physiological biomarkers (progesterone thermal shifts, vagal RMSSD tone, and sympathetic electrodermal conductance).
- **Hardware Integration:** Body-worn ₹1,800 ($21.70 USD) sensor pod using an Espressif ESP32-S3 streaming 4-channel telemetry at 20Hz:
  1. Optical PPG (530nm) & Beer-Lambert law ($I = I_0 e^{-\epsilon C d}$)
  2. Electrodermal Activity (GSR) & Ohm's Law ($G = 1/R = I/V$)
  3. Maxim DS18B20 digital temperature ($0.0625^\circ\text{C}$ resolution)
  4. InvenSense MPU6050 6-DoF IMU for motion gating ($|A_{\text{comp}}| > 0.25g$)
  5. Ambient BME280 thermal gradient ($\Delta T$) and BH1750 photoperiod lux (<10 lux melatonin threshold)
- **Zero Fake Data Policy:** Every byte of telemetry is verified with a 16-bit CRC-16-IBM checksum (`$CP3` protocol) and an active 1.5s hardware watchdog.

---

## 2. DIRECTORY MAP & SYSTEM COMPONENTS

### 🎨 Desktop Workstations (`desktop/`) — PySide6 / Qt GUI
- `desktop/doctor_app/`: High-Altitude Doctor Cockpit, Rotterdam 2023 criteria visualization, XAI waterfall, and clinical decision support.
- `desktop/patient_app/`: Patient Engagement Hub, cycle calendar, recovery timers, pain tracker, and symptom logs.
- `desktop/clinical_simulator_widget.py`: Interactive physiological simulator (allows doctors/students to tune hormone levels and observe twin dynamics in real time).
- `desktop/model_trainer_widget.py` & `desktop/model_trainer_app.py`: Machine learning training studio and holdout validation suite.
- `desktop/unified_workstation.py`: Unified workstation launcher integrating all modes.
- `desktop/ui_components.py`: Custom PySide6 UI widgets, glassmorphism cards, animated telemetry graphs, and status badges.
- `desktop/workstation_theme.py`: Global dark-mode palette, typography, and QSS style sheets.

### 🧠 Production Core Engine (`src/`) — Python ML & Bio-Math
- `src/core/personal_baseline.py`: Welford's Single-Pass Recurrence Algorithm (1962) computing continuous mean and variance with zero RAM overflow; Robust MAD ($1.4826 \times \text{MAD}$) Z-scores.
- `src/core/quality_control.py`: 4-tier Signal Quality Indexing (SQI) for PPG, EDA, and thermal telemetry.
- `src/core/feature_extraction.py`: 20Hz sliding window physiological feature extraction.
- `src/disease_modules/hormonal_neural_ode.py`: Mechanistic HPO axis 7-variable coupled differential equations solved via Runge-Kutta 4th Order (RK4).
- `src/disease_modules/multimodal_ai.py`: Gated Cross-Attention Static (clinical tabular) + Dynamic (20Hz timeseries) fusion network.
- `src/disease_modules/longitudinal_forecaster.py`: Parametric Weibull hazard model ($S(t) = \exp(-(t/\lambda)^k)$) for next-cycle forecasting.
- `src/disease_modules/counterfactual_recourse.py`: Actionable delta vector optimization finding minimal lifestyle perturbations to reverse clinical risk.
- `src/disease_branches/`:
  - `pcos_engine.py`: Rotterdam 2023 consensus engine (Phenotypes A, B, C, D).
  - `endometriosis_engine.py`: 4-quadrant pelvic pain mapping, #Enzian classification, and Triple Warning system.
  - `diabetes_engine.py`: Continuous glucose dynamics, Nathan eA1c formula, and clearance ODE.
  - `autonomic_pots_engine.py`: NASA 10-Minute Active Standing test with orthostatic HR delta $\ge 30\text{ bpm}$.
  - `thyroid_engine.py`: Barnes basal body temperature nadir & deiodinase conversion ratio.
- `src/signal_processing/`: DC-Blocker IIR filters, Pan-Tompkins QRS peak detection, RMSSD, SDNN, and pNN50 HRV engines.
- `src/personal_twin/bayesian_calibration.py`: Normal-Inverse-Gamma (NIG) conjugate Bayesian updating.
- `src/serial_io/packet_parser.py`: Embedded `$CP3` protocol parser and CRC-16-IBM hardware verification.

### 📱 Mobile Applications (`android/`) — Kotlin & Jetpack
- `android/doctor/`: Clinician Android app (patient list, diagnostic radar charts, alerts).
- `android/patient/`: Patient Android app (daily symptom check-in, Bluetooth sensor sync, cycle tracker).

### 🌐 Web Frontend (`website/`) — Modern Web Portal
- `website/index.html`: Web-based twin portal and exhibition showcase.
- `website/style.css`: Modern responsive CSS styling with clean dark aesthetic and CSS grid/flexbox.
- `website/script.js`: Interactive telemetry visualizer and simulation charts.

### ⚡ Embedded Firmware & Hardware (`hardware/`) — C++ / Arduino / ESP32-S3
- `hardware/esp32s3/`: ESP32-S3 firmware with hardware timer interrupts (20Hz), ADC oversampling, and CRC-16 calculation.
- `hardware/arduino/`: Arduino Mega sensor hub firmware.
- `hardware/pcb/` & `hardware/wiring_diagram.md`: Circuit schematics, BOM, and pin connections.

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
