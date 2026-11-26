# AGENTS.md — Mandatory Brain-First Protocol (Save Quota)

> **STOP BEFORE SCANNING THE REPO.**
> This repository has 3,500+ files (mostly Android build artifacts, docs, datasets, and exports).
> **NEVER** run repo-wide `find`, `glob`, `list_dir`, or recursive `grep` from the workspace root.

## Mandatory Workflow for EVERY Task

1. **Read [`brain/INDEX.md`](brain/INDEX.md) FIRST** — it routes you to the exact 1–2 topic `.md` files you need:
   - `brain/ARCHITECTURE.md` — System dataflow, active vs legacy dirs, core data models
   - `brain/ML_AND_DISEASE.md` — 5 disease branches, AI engines, training, honest eval, saved models
   - `brain/UI_DESKTOP.md` — Patient/Doctor/Unified workstations, widgets, design system
   - `brain/DATABASE_AND_TWIN.md` — SQLite DBs, Personal Twin, security, FHIR, PDF/OCR reports
   - `brain/HARDWARE_AND_IO.md` — ESP32-S3/Arduino firmware, serial/BLE/TCP readers, DSP
   - `brain/MOBILE_AND_WEB.md` — Exact Android `.kt` paths & `website/` portal
   - `brain/TESTING_AND_COMMANDS.md` — All 38 pytest files, launch commands, utility scripts
   - `brain/CONVENTIONS_AND_RULES.md` — Clinical honesty, patient isolation, maintenance rules
2. **Use `brain/*.md` in place of scanning** to get exact file paths and class/function names.
3. **Targeted reads only**: For large files (`desktop/patient_app/main.py`, `disease_branch_views.py`, `doctor_app/main_enhanced.py`, `model_trainer_widget.py`), grep inside that single file first and read only the needed line range.
4. **Never scan blacklisted directories** unless explicitly asked: `android/`, `data/`, `docs/`, `notebooklm_all_docs/`, `chrono_pcos_project V8/`, `exports/`, `catboost_info/`, `.venv/`, `dist/`, `DIST/`.
5. **Keep `brain/` updated**: If you add, rename, or remove files, major symbols, tests, or commands, update the relevant `brain/*.md` file before finishing.

Canonical project methodology: [`PROJECT_RULES.md`](PROJECT_RULES.md).
