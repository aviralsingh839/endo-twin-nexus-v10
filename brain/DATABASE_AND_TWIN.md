# Database, Personal Twin, Security, Interoperability & Reports

> Consult this file for SQLite storage, patient isolation, self-learning personal baselines, security/encryption, FHIR export, i18n, PDF reports, and OCR.

---

## 1. Local-First Databases & Security (`database/` & `src/utils/`)

| File | Lines | Key Classes | Purpose |
| :--- | :---: | :--- | :--- |
| `database/database.py` | 776 | `LocalDatabase` | Local-first SQLite database (V8.3+ ecosystem) |
| `database/endo_twin_database.py` | 563 | `EndoTwinDatabase` | Enhanced SQLite schema for ENDO-TWIN research framework |
| `database/security.py` | 199 | `AuthManager`, `EncryptionManager`, `RoleManager`, `AuditLogger`, `DataPortabilityManager` | Auth, encryption (`cryptography`), RBAC, audit logs, export/portability |
| `src/utils/history_store.py` | 943 | `HistoryStore` | Local offline SQLite store for historical telemetry & sessions |
| `src/disease_branches/isolated_branch_store.py` | 359 | `IsolatedBranchStore` | Per-patient, per-disease-branch isolated persistence |
| `src/utils/storage.py` | 37 | `append_row_csv`, `dataclass_to_row`, `load_csv_if_exists`, `save_dataframe` | CSV raw/derived storage helpers |

---

## 2. Personal Digital Twin & Self-Learning (`src/personal_twin/`)

All personal twin state is **strictly patient-scoped** — never mix records across patients.

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/personal_twin/adaptive_model.py` | 248 | `MetricState`, `PersonalAdaptiveModel` | Welford online mean/std adaptive model per patient |
| `src/personal_twin/bayesian_calibration.py` | 195 | `BayesianPrior`, `BayesianBiometricState`, `BayesianPersonalTwinCalibrator` | Bayesian online biometric calibration (V9.5) |
| `src/personal_twin/baseline_capture.py` | 112 | `BaselineCapture` | 60s gated real-data baseline capture (V9) |
| `src/personal_twin/baseline_store.py` | 42 | `baseline_engine`, `baseline_summary` | Patient-scoped baseline storage helpers |
| `src/personal_twin/profile_store.py` | 436 | `load_state`, `resolve_patient_name`, `get_latest_self_learned_participant`, `list_profiles`, `get_profile`, `get_active_participant` | Local patient-scoped Personal Twin registry |
| `src/personal_twin/onboarding.py` | 620 | `PersonalTwinOnboarding`, `PeopleManagerDialog` | Profile manager & onboarding wizard (Tab 5: `☁️ Cloud Login & Sync` -> Render `cloud_sync_server/`) |
| `src/personal_twin/participant_selector.py` | 109 | `ParticipantSelector`, `choose_participant` | Shared patient selector dialog for desktop apps |
| `src/personal_twin/self_learning_app.py` | 472 | `SelfLearningWindow`, `row_to_feature`, `main` | Standalone Personal Twin workstation |

---

## 3. Core Baselines, Longitudinal & Framework Layers

| File | Lines | Key Classes | Purpose |
| :--- | :---: | :--- | :--- |
| `src/core/personal_baseline.py` | 476 | `MetricStats`, `PersonalBaseline`, `PersonalBaselineEngine` | Core personal baseline engine (Z-score deviations) |
| `src/core/longitudinal_engine.py` | 404 | `MetricLongitudinal`, `LongitudinalReport`, `LongitudinalEngine` | Multi-day/week trend analysis |
| `core/chrono_metabolic/__init__.py` | 188 | `SignalCategory`, `ChronoComponent`, `ChronoMetabolicFingerprint` | Chrono-metabolic fingerprinting |
| `endo_twin/baseline/personal_baseline.py` | 70 | `PersonalBaselineEngine` | Top-level framework baseline wrapper |
| `endo_twin/identity/patient_identity.py` | 86 | `PatientIdentityRecord`, `PatientIdentity` | Stable IDs & patient-scoped query guard |
| `endo_twin/interfaces/patient_interface.py` | 14 | `PatientInterface` | Single-patient scope (never global list) |
| `endo_twin/interfaces/doctor_interface.py` | 15 | `DoctorInterface` | Multi-patient context switcher |
| `endo_twin/longitudinal/longitudinal_engine.py` | 82 | `LongitudinalEngine` | Framework longitudinal engine |
| `endo_twin/provenance/provenance.py` | 93 | `ProvenanceLabel`, `ProvenanceRecord`, `ProvenanceTracker` | First-class data provenance tracking |
| `endo_twin/uncertainty/uncertainty.py` | 85 | `UncertaintyModel` | Uncertainty & limitations model |
| `endo_twin/registry/model_registry.py` | 122 | `ModelVersion`, `ModelRegistry` | Model version & metadata registry |
| `src/endo_twin/*` | — | `GeneralBaselineEngine`, `GeneralLongitudinalEngine`, `GeneralPhysiologyEngine`, `GeneralProvenanceTracker` | Disease-agnostic general engines under `src/` |

---

## 4. Interoperability, i18n, Reports, OCR & Care Discovery

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `core/interoperability/fhir_exporter.py` | 212 | `FHIRExporter` | HL7 FHIR R4 bundle export |
| `core/i18n/translator.py` | 142 | `GlobalTranslator` | i18n & population-adjusted clinical benchmarks |
| `reports/report_generator.py` | 133 | `ReportGenerator` | Standard clinical report generator |
| `src/utils/pdf_clinical_dossier.py` | 430 | `ClinicalDossierPDFGenerator`, `compute_dossier_hash`, `main` | Multi-page PDF clinical dossier generator |
| `src/utils/clinical_report_charts.py` | 677 | `ClinicalReportChartGenerator`, `generate_all_clinical_report_charts` | Publication-grade report charts |
| `src/utils/report.py` | 86 | `weekly_report_text`, `write_pdf_report` | Weekly text + PDF report |
| `src/utils/lab_report_ocr.py` | 228 | `ParsedLabReport`, `LabReportOCRParser` | Lab report OCR parser & clinical imputer (V9.5) |
| `src/utils/report_parser.py` | 231 | `ClinicalReportParser` | Structured clinical report parser |
| `src/utils/qr_encoder.py` | 439 | `QRError`, `QREncoder`, `QRCode`, `make_qr_code` | Dependency-free QR code encoder |
| `src/utils/public_study.py` | 132 | `PublicStudy`, `PublicStudyManager` | Anonymous 3-day public wearable study coordinator |
| `src/utils/logger.py` | 63 | `get_app_logger`, `get_sensor_logger`, `get_serial_logger`, `get_model_logger`, `get_database_logger`, `setup_logging` | Multi-channel logging |
| `provider_network/care_discovery.py` | 205 | `Provider`, `CareDiscoveryEngine`, `SupplyDiscoveryEngine` | Care & supply discovery engine |
