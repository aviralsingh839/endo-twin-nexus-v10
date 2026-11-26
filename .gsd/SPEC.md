# ENDO-TWIN NEXUS — UI/UX Refactoring Specification

**Status:** FINALIZED

## Objective
Refactor the desktop UI of **ENDO-TWIN NEXUS** (PySide6) across all three workstations so that every window, tab, subtab, chart, modal, and icon matches the visual design system and pixel-exact reference blueprints stored in:
- `docs/ui_references/UI_REFERENCE_INDEX.md`
- `docs/ui_references/00_brand_logo_and_icons.png`
- `docs/ui_references/patient/01_dashboard.png` – `32_profile_edit_modal.png`
- `docs/ui_references/self_learning/33_self_learning_main.png` – `34_self_learning_profile_modal.png`
- `docs/ui_references/doctor/35_doc_dashboard.png` – `51_doc_settings.png`
- `docs/ui_references/icons/logo_endo_twin_nexus.svg` and `docs/ui_references/icons/icon_*.svg` (24 icons)

## Strict Guardrails
1. **Zero Backend Breakage**: Do NOT break ML inference, hardware serial/BLE, database, or patient-isolation logic.
2. **Test Preservation**: `pytest` must pass after every phase with 0 regressions, plus new behavioral UI tests for Display Mode, unit conversion, `(i)` popovers, and the 10-day PCOD gate.
3. **Zero / Minimal Emojis**: Replace all UI emojis with uniform `1.5px` stroke SVGs from `docs/ui_references/icons/`.

## Core Functional Requirements
1. **Clinical Light Theme (Default) + Optional Dark Mode**:
   - Canvas `#F8FAFC`, Card `#FFFFFF` (`1px solid #E2E8F0`, `12px` radius), Clinical Teal `#0D9488`, Calm Indigo `#4F46E5`, Doctor Navy `#0F172A`, Healthy `#059669`, Caution `#D97706`, Alert `#DC2626`, Muted `#64748B`.
2. **Settings-Driven Display Mode (`Normal Person View` = Default)**:
   - Persisted in user settings (`normal` [Default], `informed`, `clinical`).
   - `Normal Person View` translates clinical jargon into everyday language, adds `HealthyRangeBarWidget` ("Healthy Range vs. Your Reading"), and shows clean comparative graphs with shaded Healthy Target Bands + 1-sentence plain-English takeaways.
3. **Mistake-Proof Convertible Inputs & `(i)` Calculation Impact Popovers**:
   - Bidirectional live unit conversion without precision loss:
     - Height: `ft & in` (two clean inputs) <-> `cm`
     - Weight: `kg` <-> `lb`
     - Temperature: `°C` <-> `°F`
     - Glucose / Labs: `mg/dL` <-> `mmol/L`
   - Inline `Example:` helper text + range validation on every input field.
   - Clickable circular `(i)` button on every metric card, graph header, and input field explaining what it means, what it changes in ENDO-TWIN calculations, and how it weights the model.
4. **Accuracy-First Minimum Analysis & Wait-Time Indicators**:
   - Explicit minimum required windows (optimized for highest clinical accuracy, not fastest):
     - Minimum `10-minute` stabilized skin-contact wear for HRV/Temp/GSR.
     - Minimum `10-day` longitudinal timeline threshold (`Day 10: Min Window for Accuracy`) for high-confidence PCOD/PCOS estimation in Doctor Workstation (sub-10-day patients held in `Preliminary` status).
     - Honest deep ensemble inference timing (~45s).
5. **Doctor-Only Clinical Workstation**:
   - Deep navy `#0F172A` top header with `CLINICIAN-ONLY WORKSTATION` badge, all 13 sidebar tabs + 5 Patient Profile subtabs, dual-unit display (`cm` & `ft/in`, `mg/dL` & `mmol/L`), and PCOD estimation/healing gates.
