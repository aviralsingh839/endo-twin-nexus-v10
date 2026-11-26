# System Architecture & Repository Map

> Consult this file instead of listing or scanning directories.

---

## 1. End-to-End Data Flow

```text
[Wearable Hardware: ESP32-S3 / Mega Lab / ESP8266]
        │  $CP3 CRC Telemetry (USB Serial / Wi-Fi TCP / BLE GATT)
        ▼
[src/serial_io/]  (arduino_reader, network_reader, ble_reader, packet_parser)
        │  SensorSample
        ▼
[src/signal_processing/]  (ppg, analog_ppg, ecg, gsr, hrv, imu, spo2, temperature, environment)
        │  Cleaned physiological metrics
        ▼
[src/core/]  (raw_calibration, quality_control, feature_extraction, shared_features)
        │  FeatureVector / SharedPhysiologicalFeatures
        ├─────────────────────────────────────────────┐
        ▼                                             ▼
[database/ & src/utils/history_store.py]    [src/personal_twin/ & src/core/personal_baseline.py]
 (Local SQLite, Patient Isolation, Auth)     (Welford Online Mean/Std, Bayesian Calibration)
        │                                             │
        └──────────────────────┬──────────────────────┘
                               ▼
[src/disease_branches/ & src/disease_modules/ & src/fusion/]
 (5 Disease Branches: PCOS, Endometriosis, Diabetes, POTS, Thyroid + XAI + Neural ODE + Conformal)
                               │
                               ▼
[desktop/ (PySide6) | android/ (Kotlin) | website/ (Web Portal) | reports/ & FHIR]
```

---

## 2. Top-Level Directory Map (Active vs Legacy)

### Active Core Code
| Directory | Purpose | Status |
| :--- | :--- | :--- |
| `src/` | Primary Python engine: config, data models, signal processing, serial I/O, core baselines, 5 disease branches, disease modules, AI training/evaluation, personal twin, utilities | **ACTIVE** |
| `desktop/` | Modern PySide6 desktop workstations (Patient App, Doctor App, Unified Workstation, Model Trainer, Design System) | **ACTIVE** |
| `database/` | Local-first SQLite schema (`LocalDatabase`, `EndoTwinDatabase`) + `security.py` (Auth, Encryption, Audit) | **ACTIVE** |
| `core/` | High-level wrappers + active `i18n/translator.py`, `interoperability/fhir_exporter.py`, `sensors/sensor_manager.py`, `chrono_metabolic/` | **ACTIVE** |
| `endo_twin/` | Top-level ENDO-TWIN research framework (baseline, identity, interfaces, longitudinal, models, physiology, provenance, registry, uncertainty) | **ACTIVE** |
| `disease_models/` | `chrono_pcos/` disease-model plugin adapter (`ChronoPCOSDiseaseModel`, `RealPCOSModelAdapter`) | **ACTIVE** |
| `services/` | Local LAN phone/workstation bridge (`services/bridge/server.py`) | **ACTIVE** |
| `provider_network/` | Care & supply discovery (`provider_network/care_discovery.py`) | **ACTIVE** |
| `reports/` | Report generation (`reports/report_generator.py`) | **ACTIVE** |
| `hardware/` | ESP32-S3, Arduino Mega, ESP8266 firmware + PCB Gerbers/BOM/Schematics (`hardware/legacy/` is archived) | **ACTIVE** |
| `website/` | Static Patient Web Portal (`index.html`, `script.js`, `style.css`) | **ACTIVE** |
| `android/` | Kotlin/Compose Patient & Doctor mobile apps (only ~15 `.kt` files; rest is Gradle/build) | **ACTIVE** |
| `models/` | Trained `.joblib` ensembles, manifests, and calibration plots | **ACTIVE** |
| `tests/` | 38 pytest test suites covering all engines, UI, hardware honesty, security, isolation | **ACTIVE** |
| `launcher/` & `LAUNCH/` | Engineering Control Center (`launcher/main.py`) and one-click `.sh` launch scripts | **ACTIVE** |
| `scripts/` | Build, dataset, PDF/DOCX/HTML deck generation, and validation scripts | **ACTIVE** |

### Legacy / Reference / Do-Not-Scan
| Directory | Purpose |
| :--- | :--- |
| `src/ui/` & `apps/main/` | Earlier V8.3 PySide6 UI (`MainWindow`, `EndoTwinMainApp`) — superseded by `desktop/` for V9+ |
| `demo/` | Science-fair 16/17-step demo runners (`demo_flow.py`, `full_showcase.py`) |
| `chrono_pcos_project V8/` | Archived V8 snapshot (**do not edit/scan**) |
| `docs/`, `notebooklm_all_docs/`, `exports/`, `data/` | Documentation, datasets, exported reports (**do not scan**) |

---

## 3. Core Data Models & Configuration

| File | Key Symbols | Role |
| :--- | :--- | :--- |
| `src/config.py` (149L) | `UserProfile` | Global paths, thresholds, and user profile config |
| `src/data_models.py` (368L) | `SensorQuality`, `SensorSample`, `FeatureVector`, `SharedPhysiologicalFeatures`, `HormoneEstimate`, `RiskResult` | Canonical typed dataclasses passed across the entire pipeline |
| `src/endo_twin/core/measurement.py` (301L) | `ProvenanceLabel`, `MeasurementType`, `SensorReading`, `Measurement`, `Feature`, `Observation` | Disease-agnostic measurement & provenance types |
| `src/endo_twin/core/patient.py` (154L) | `Patient`, `PatientIdentity` | Disease-agnostic patient identity model |
| `src/endo_twin/core/twin_core.py` (257L) | `EndoTwinConfig`, `EndoTwinCore` | General platform orchestrator (no disease-specific assumptions) |
| `src/endo_twin/models/disease_model_interface.py` (233L) | `DiseaseModelCategory`, `DiseaseModelManifest`, `DiseaseModelResult`, `DiseaseModel` | Abstract plugin contract for all disease models |
| `src/endo_twin/models/model_registry.py` (249L) | `GeneralModelInfo`, `ModelRegistry`, `get_global_registry` | Global model registration & lookup |
| `endo_twin/core/twin.py` (130L) | `TwinConfig`, `EndoTwinCore` | Top-level research framework orchestrator (mirrors `src/endo_twin/`) |

> **Important Dual-Namespace Note**: Both `endo_twin/` (top-level) and `src/endo_twin/` exist because `pytest.ini` sets `pythonpath = . src`. Always check imports in the calling file before editing either one.
