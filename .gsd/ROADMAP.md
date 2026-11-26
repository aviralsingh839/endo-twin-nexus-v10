# ENDO-TWIN NEXUS — UI Refactoring Roadmap

## Phase 1: Shared Design System, SVG Icon Loader & Reusable Components
- **Scope**: `desktop/workstation_theme.py`, `desktop/ui_components.py`, and shared UI helper module(s) under `desktop/`.
- **Deliverables**:
  - Clinical Light Theme (Default) + Dark Mode toggle tokens matching `docs/ui_references/00_brand_logo_and_icons.png`.
  - Dynamic SVG icon loader (`load_svg_icon`) consuming `docs/ui_references/icons/*.svg`.
  - Persisted global Display Mode state (`normal` [Default], `informed`, `clinical`).
  - Reusable widgets: `HealthyRangeBarWidget`, `InfoPopoverButton` (`(i)`), `ConvertibleUnitInput` (`ft & in <-> cm`, `kg <-> lb`, `°C <-> °F`, `mg/dL <-> mmol/L`, `Example:` hints + validation), `AccuracyTimingBanner`, and clean comparative chart helper.
  - Behavioral unit tests proving unit conversion math, validation bounds, display-mode persistence, and SVG loading.

## Phase 2: Patient Workstation Refactor
- **Scope**: `desktop/patient_app/main.py` and `desktop/patient_app/disease_branch_views.py`.
- **Deliverables**:
  - Clean white sidebar + SVG icons (zero emojis), topbar with `Normal Person View (Default)` pill + unit badge, and rounded pill subtabs matching `docs/ui_references/patient/01_*.png`–`32_*.png`.
  - Refactored Dashboard, all 5 Disease Care Branches (`PCOS`, `Endometriosis`, `Diabetes`, `Thyroid`, `POTS`), all 6 Tabbed Hubs (25 subtabs), Settings Display Mode & Unit preferences, and 4-tab Profile Edit Dialog (`ft & in <-> cm`, examples, `(i)` popovers).

## Phase 3: Self-Learning Personal Twin Workstation Refactor
- **Scope**: `src/personal_twin/self_learning_app.py`.
- **Deliverables**:
  - Zero-emoji SVG icons & clinical theme matching `docs/ui_references/self_learning/33_*.png`–`34_*.png`.
  - Personal Learned Baseline vs. General Population Norm comparative graph (with Day 10 baseline lock), delta cards, `(i)` weight-shift explainers, accuracy-first calibration status (`60/60 Stabilized Samples • Min 10-Min Wear`), and upgraded Profile dialog (`ft & in / cm`, examples, `(i)` popovers).

## Phase 4: Doctor-Only Clinical Workstation Refactor
- **Scope**: `desktop/doctor_app/main_enhanced.py`, `desktop/doctor_app/patient_management.py`, `desktop/doctor_app/ten_minute_wear_diagnostic.py`.
- **Deliverables**:
  - Deep navy `#0F172A` `CLINICIAN-ONLY WORKSTATION` header, all 13 monochrome SVG sidebar tabs, and all 5 Patient Profile subtabs matching `docs/ui_references/doctor/35_*.png`–`51_*.png`.
  - Flagship **10-Day PCOD Timeline** enforcing Day 10 vertical threshold (sub-10-day held in `Preliminary`), Accuracy-First Timing Panel (`10-Min Wear`, `10-Day Window`, `~45s Deep Ensemble`), dual-unit displays, and 10-Min Diagnostic stabilized curve.
  - Full `pytest` regression + offscreen PySide6 smoke & visual verification across all 3 workstations.
