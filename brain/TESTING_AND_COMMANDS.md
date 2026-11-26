# Testing, Run Commands & Utility Scripts

> Use this file to run the exact targeted test or command without searching `tests/` or `scripts/`.

---

## 1. Running Tests (`pytest`)

Config in `pytest.ini`: `testpaths = tests`, `addopts = -ra`, `pythonpath = . src`.
Always prefer running **targeted** test files first, then the full suite when needed:

```bash
# Activate or use workspace venv directly
.venv/bin/pytest tests/<test_file>.py -q
# Full suite
.venv/bin/pytest -q
```

### Categorized Test Suite Map (`tests/` — 38 files)

**Disease Branches & AI Models**
- `tests/test_disease_branches.py` — 5 disease branches (PCOS, Endo, Diabetes, POTS, Thyroid)
- `tests/test_disease_modules.py` — Core disease modules
- `tests/test_ai_model_upgrades_v95.py` — V9.5 AI upgrades (Multimodal, Neural ODE, DiCE, Survival, Bayesian, OCR)
- `tests/test_patient_app_ai_upgrades.py` — Patient App AI upgrade widgets
- `tests/test_pcos_healing.py` — PCOS/PCOD healing trajectory & complications
- `tests/test_patient_metrics_and_pcod.py` — Patient metrics & PCOD
- `tests/test_honest_evaluation.py` — V10.0 leakage-free honest evaluation gates & ECE/bootstrap CIs
- `tests/test_model_training_augmented.py` — Augmented model training pipeline
- `tests/test_model_trainer_tab.py` — Model Trainer UI widget
- `tests/test_fusion.py` — Multimodal fusion engine
- `tests/test_chrono_metabolic.py` — Chrono-metabolic fingerprinting
- `tests/test_science_v861.py` — V8.6.1 scientific methods
- `tests/test_validation.py` — Validation checks

**Personal Twin, Baselines & Isolation**
- `tests/test_personal_twin.py` — Personal twin adaptive model & profile store
- `tests/test_baseline.py` — Personal baseline engine
- `tests/test_longitudinal.py` — Longitudinal engine
- `tests/test_endo_twin_isolation.py` — ENDO-TWIN platform isolation
- `tests/test_multi_patient_isolation.py` — Multi-patient data isolation (critical!)

**Desktop UI & Workstations**
- `tests/test_all_disease_tabs_verification.py` — All 5 disease tabs verification
- `tests/test_doctor_workstation_and_10min_wear.py` — Doctor workstation & 10-min wear diagnostic
- `tests/test_design_system_ui.py` — Design system widgets & unit conversion
- `tests/test_workstations.py` — General workstation tests
- `tests/test_v86_workstations.py` — V8.6 workstations
- `tests/test_upgrades_v9.py` — V9 upgrades
- `tests/test_website_portal.py` — Website portal (previous `website/`)
- `tests/test_showcase_website.py` — Interactive project showcase website (`showcase/`)

**Hardware, Sensors & Bridge**
- `tests/test_hardware_honesty_and_auto_sync.py` — Hardware honesty & auto-sync (critical!)
- `tests/test_hardware_failures.py` — Hardware disconnect/failure handling
- `tests/test_esp32s3_cp2_compatibility.py` — ESP32-S3 `$CP2`/`$CP3` packet compatibility
- `tests/test_wearable_auto_calibration.py` — Raw auto-calibration
- `tests/test_sensor_manager.py` — Modular sensor manager
- `tests/test_sensor_quality.py` — Signal quality control
- `tests/test_prototype_lab.py` — Prototype lab widget
- `tests/test_bridge.py` — Local LAN bridge server

**Database, Security, Interop & Care**
- `tests/test_database.py` — SQLite schemas & CRUD
- `tests/test_security.py` — Auth, encryption, RBAC, audit logs
- `tests/test_fhir_exporter.py` — HL7 FHIR R4 export
- `tests/test_i18n_translator.py` — i18n & population benchmarks
- `tests/test_care_discovery.py` — Care & supply discovery

---

## 2. Common Launch & Training Commands

```bash
# Control Center / Main Launcher
./START.sh                     # or ./ENDO_TWIN.sh

# Individual Desktop Workstations
./LAUNCH/PATIENT_APP.sh
./LAUNCH/PATIENT_APP_DEMO.sh
./LAUNCH/DOCTOR_PC.sh
./LAUNCH/UNIFIED_WORKSTATION.sh
./LAUNCH/MODEL_TRAINER.sh
./LAUNCH/WEBSITE.sh
./LAUNCH/SHOWCASE.sh

# Model Training & CLI Inference
.venv/bin/python src/train_models.py
.venv/bin/python src/train_multi_disease.py
.venv/bin/python src/disease_branches/train_branch_models.py
.venv/bin/python src/predict_pcos.py

# Demo & Diagnostics
.venv/bin/python run_demo.py
./scripts/v9_ready_check.sh
./scripts/diagnostics.sh
./scripts/validate-all.sh
```

---

## 3. Key Utility Scripts (`scripts/`)

- **Validation & Diagnostics**: `scripts/validate_sensors.py`, `scripts/v9_ready_check.sh`, `scripts/diagnostics.sh`, `scripts/validate-all.sh`
- **Data & Metrics**: `scripts/dataset_links.py`, `scripts/generate_synthetic_dataset.py`, `scripts/import_public_study.py`, `scripts/update_metrics_docs.py`
- **Docs / Exhibition / Packaging**: `scripts/generate_v10_presentation.py` (V10.0 18-slide PPTX + HTML deck), `scripts/v10_deck_assets.py`, `scripts/verify_v10_presentation.py`, `scripts/build_cbse_investigatory_project_book.py`, `scripts/generate_cbse_docx.py`, `scripts/generate_cbse_student_project_report.py`, `scripts/build_html_deck.py`, `scripts/generate_presentation.py`, `scripts/build_gamma_ppt_zip.py`, `scripts/build_pcb_master_book_pdf_and_txt.py`, `scripts/create_gerber_zip.py`, `scripts/build_chatbot_zip.py`, `scripts/create_compact_assessment_zip.py`
