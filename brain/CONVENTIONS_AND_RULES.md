# Project Conventions, Clinical Invariants & Brain Maintenance

> Mandatory engineering and scientific guardrails for all changes in ENDO-TWIN NEXUS.

---

## 1. Non-Negotiable Domain Invariants

1. **Not a Medical Device**: Every UI surface, report, and explanation must frame outputs as *research / risk-screening estimates*, never clinical diagnoses.
2. **Strict Patient Isolation**:
   - Patient App & Personal Twin must scope **all** queries, baselines, and branch stores to a single `patient_id`.
   - Never leak data between patients (verify with `tests/test_multi_patient_isolation.py` and `tests/test_endo_twin_isolation.py`).
3. **Hardware Honesty**:
   - Never fabricate or silently simulate sensor data when hardware is disconnected.
   - Demo/synthetic streams (`DemoSensorStream`) must be explicitly labeled as demo/synthetic (`ProvenanceLabel`).
   - Verify hardware-facing edits with `tests/test_hardware_honesty_and_auto_sync.py`.
4. **Honest ML Evaluation**:
   - Never leak test data into training/scaling/imputation.
   - Never evaluate real-world accuracy on synthetic cohorts (`src/synthetic_for_testing/` is for testing/stress-testing only).
   - Respect abstain/uncertainty gates in `src/evaluation/honest_eval.py` and `src/endo_twin/uncertainty/general_uncertainty.py`.

---

## 2. Quota & Context Hygiene Rules

1. **Brain-First**: Always start at `brain/INDEX.md` and read only the 1–2 relevant `brain/*.md` files.
2. **Never Repo-Scan**: Never run `find`, `glob`, or recursive `grep` from repo root unless `brain/` genuinely lacks the path.
3. **Never Read Huge Files Whole**:
   - `desktop/patient_app/main.py` (7,701L)
   - `desktop/patient_app/disease_branch_views.py` (4,419L)
   - `desktop/doctor_app/main_enhanced.py` (2,275L)
   - `desktop/model_trainer_widget.py` (2,136L)
   - `src/ui/main_window.py` (1,570L)
   - `desktop/ui_components.py` (1,547L)
   - Always grep for the target symbol inside that single file, then `view_file` only the needed line window.
4. **Empirical Proof**: Before declaring a task done, run the relevant targeted `pytest` file(s) from `brain/TESTING_AND_COMMANDS.md` and capture the actual output.

---

## 3. GSD & Workspace Workflow Integration

- Canonical workflow rules live in `PROJECT_RULES.md` and `.gemini/GEMINI.md`.
- `.gsd/` holds GSD templates, `SPEC.md`, and `ROADMAP.md`.
- `brain/` is the **fast codebase index** used in place of scanning across all workflows (`/plan`, `/execute`, `/debug`, `/verify`, and ad-hoc tasks).

---

## 4. Brain Maintenance Protocol (Keep `brain/` Accurate)

Whenever a task modifies the codebase structure:
- **Added/removed/renamed a module or class** → update the matching table in `brain/*.md`.
- **Added a new test file or script** → add one line to `brain/TESTING_AND_COMMANDS.md`.
- **Changed a hardware pinout or protocol** → update `brain/HARDWARE_AND_IO.md`.
- Keep every `brain/*.md` file **concise, tabular, and under ~150 lines** so it stays ultra-cheap to load.
