# ENDO-TWIN NEXUS V11 — Consolidated Technical Reference (Final Engineering Hybrid)

> **Research / Risk-Screening Innovation Prototype (V11.0 Hybrid)**  
> *Not a medical device. Not clinically validated. Does not produce a medical diagnosis.*  
> *All V11 research-dynamics outputs are experimental physiological analyses; clinical decisions require qualified healthcare professionals.*

---

## 1. Executive Summary of the V11 Final Engineering Upgrade

ENDO-TWIN NEXUS V11 upgrades the V10.0 multimodal digital twin with **leakage-free ML evaluation**, **auditable split-conformal uncertainty**, **gap-aware physiological recovery & cross-signal dynamics**, **longitudinal Dynamic Endocrine Signature (DES)** tracking, **Morlet wavelet coherence & multivariate Ridge VAR forecasting**, and **29-byte BLE telemetry decoding**—all consolidated into a clean **4-module `src/research_dynamics/` package** (compiled from 18 small prototype files into 4 cohesive modules to speed up copying, packaging, and maintenance while keeping V10's 5 disease branches and Cloud Sync operational with honest provenance metadata).

---

## 2. Consolidated V11 Architecture (`src/research_dynamics/`)

| Module | Consolidated Scope | Key Functions / Classes |
| :--- | :--- | :--- |
| [`signal_dynamics.py`](../src/research_dynamics/signal_dynamics.py) | ENDO-ECHO, ENDO-SYNC, gap-aware precision, Morlet wavelet, clock drift, IMU motion bouts, telemetry filtering | `measured_features`, `fit_recovery`, `segment_annotated_event`, `recovery_models`, `recovery_precision`, `lagged_correlation`, `spectral_coherence`, `desynchronization`, `align_series`, `detect_activity`, `motion_events`, `network`, `weighted_edi`, `delay_precision`, `estimate_clock_mapping`, `wavelet_relationship` |
| [`modeling_validation.py`](../src/research_dynamics/modeling_validation.py) | ENDO-FORECAST (Kalman, BOCPD, Ridge VAR, alert eval), Longitudinal DES, ENDO-QUERY (Gaussian VoI), Adaptive Acquisition Controller, Grouped Nested CV & A–H Paired Ablation | `rolling_resilience`, `forecast_local_level`, `walk_forward`, `online_change_probability`, `multivariate_forecast`, `alert_evaluation`, `signature`, `redundancy`, `session_features`, `historical_signature`, `measurement_candidates`, `rank_observations`, `Controller`, `nested_grouped`, `conformal_threshold`, `conformal_set`, `paired_comparisons`, `comparative_ablation`, `independent_calibration` |
| [`storage_and_auth.py`](../src/research_dynamics/storage_and_auth.py) | Schema v2 consent-scoped SQLite store (sessions, samples, results, audit, lab register, longitudinal DES), PBKDF2-SHA256 local operator auth, ENDO-SENSE lab CSV validator, clinical provenance guard | `ResearchStore`, `LocalAuth`, `import_observations`, `validate_and_deduplicate`, `ClinicalAssessmentUnavailable`, `require_simulated` |
| [`workbench.py`](../src/research_dynamics/workbench.py) | Unified research-only analysis dispatcher (never consumes clinical labels) | `METRICS`, `analyze` (`echo`, `sync`, `wavelet`, `multivariate`, `forecast`, `des`, `query`) |

---

## 3. Core V10 → V11 ML, Statistical & Hardware Integrity Upgrades

1. **Leakage-Free Nested CV & Participant-Aggregated Bootstrap ([`src/evaluation/honest_eval.py`](../src/evaluation/honest_eval.py))**:
   * Wraps `SimpleImputer(strategy="median")` + `StandardScaler()` *inside* `CalibratedClassifierCV` and inner Optuna/GridSearchCV pipelines so no fold-level statistics leak into inner calibration or validation folds.
   * Tunes Gradient Boosting independently on every outer fold (eliminating fold-1 hyperparameter caching across folds 2–25).
   * Keeps genuine TabPFN v2 predictions explicitly separated from fallback ensemble blends.
   * Aggregates repeated out-of-fold predictions per unique participant (`groupby("id").agg(...)`) before bootstrapping confidence intervals (preventing artificially narrowed CIs from repeated CV folds).
2. **Auditable Split-Conformal Uncertainty ([`src/endo_twin/uncertainty/general_uncertainty.py`](../src/endo_twin/uncertainty/general_uncertainty.py))**:
   * Fails closed (`ValueError`) instead of silently calibrating on the training set when sample size is insufficient.
   * Uses a single auditable LAC conformal quantile (`conformal_threshold`) with no synthetic `±half_width` probability interval.
   * Reports honest marginal coverage under exchangeability rather than claiming individual clinical certainty.
3. **Signal, Baseline & BLE Hardware Honesty**:
   * [`desktop/workstation_runtime.py`](../desktop/workstation_runtime.py): Removes PPG personal-baseline blending (`personal_baseline_hr=None`) to prevent self-fulfilling baseline feedback loops and respects explicit `participant_id`.
   * [`src/personal_twin/adaptive_model.py`](../src/personal_twin/adaptive_model.py): Adds `math.isfinite()` guard in `observe()` to reject `NaN`/`Inf` signal quality inputs.
   * [`src/serial_io/ble_reader.py`](../src/serial_io/ble_reader.py): Adds native 29-byte BLE telemetry packet decoding alongside 24-byte legacy packets and sets unmeasured ambient `lux` to `float("nan")` instead of a hardcoded `250.0`.
4. **Honest Module Naming, Stitch Workstations & Reconciled PCB V2.0**:
   * **Honest Scientific Naming (`src/disease_modules/`)**: Refactored prototypes to accurate names while preserving backward-compatible aliases: `ClassicalMorphologicalUltrasoundPrototype` (unvalidated classical morphological CV), `MechanisticHPOAxisODESimulator` (RK4 mechanistic ODE), and `WeightedClinicalTelemetryFusionEngine`.
   * **100%-Offline Stitch Bio-Telemetry Desktop Workstations (`desktop/stitch_ui/`)**: Native PySide6 + FastAPI/WebSocket Patient, Doctor, and Self-Learning workstations (`./LAUNCH/STITCH_APP.sh`, `./LAUNCH/STITCH_DOCTOR.sh`, `./LAUNCH/STITCH_SELF_LEARNING.sh`) with strict zero-fabrication live mode, explicit demo mode, and optional Render Cloud Sync (`tests/test_stitch_ui_app.py`).
   * **Reconciled V2.0 PCB Fabrication Package (`hardware/pcb/`)**: 16-pin USB-C (`TYPE-C-31-M-12`, `C165948` + 5.1 kΩ CC1/CC2), MAX30102 (`C181449` + 1.8 V LDO), DS18B20 1.2 mm thermal moat & `J3` flex-tail FPC.

---

## 4. CLI, Presentation, Doc Sync & Testing Commands

```bash
# Run consolidated V11 test suite & core integrity suites (42 test suites total)
.venv/bin/pytest -q tests/test_v11_research_suite.py tests/test_honest_evaluation.py tests/test_stitch_ui_app.py

# Run A-H participant-grouped nested CV ablation with Bonferroni paired contrasts
.venv/bin/python -m scripts.research_v11_cli ablation <cohort.csv> <config.json> <results.json>

# Run synthetic adaptive acquisition policy benchmark (sampling proxy only)
.venv/bin/python -m scripts.research_v11_cli simulate --seed 42 --replicates 20

# Build & empirically audit the 22-slide V11.0 PPTX + interactive HTML deck
.venv/bin/python scripts/generate_v11_presentation.py
.venv/bin/python scripts/verify_v11_presentation.py

# Synchronize all active Markdown docs with the verified V11.0 Addendum
.venv/bin/python scripts/sync_v11_docs_and_audit.py
```

---

## 5. Novelty, Patent Screening & Scientific Honesty Boundaries

* **Candidate Technical Concept (Event-Scoped Dual-Precision Closed-Loop Acquisition)**: Unlike existing wearable patents that adapt sampling rate solely on motion, battery, or single-metric signal confidence (e.g., `WO2025207249A1`, `US11653845B2`, `US20160301581A1`, `US20260137291A1`), V11's narrowest candidate engineering concept is an **event-scoped, authenticated closed-loop wearable controller driven simultaneously by two independent estimator uncertainty widths—post-event physiological recovery time-constant precision ($\tau$ CI width) AND cross-signal lag-coupling precision ($\Delta t$ CI width)—with gap-aware non-stitching estimation and auditable transition reason codes**.
* **Current Validation Status**: All V11 physiological dynamics, longitudinal DES, and acquisition controllers are **software-verified engineering primitives** (`pytest` + synthetic replay). Independent human cohort validation (e.g., credentialed `mcPHASES`), physical bench power/clock experiments, and registered patent-agent review remain prerequisites before clinical claims or patent filing.

