# ML Models, Disease Branches & Clinical Evaluation

> Consult this file for any task involving disease engines, AI inference, training, XAI, conformal uncertainty, or model artifacts.

---

## 1. Five Multi-Disease Branches (`src/disease_branches/`)

Each disease branch is isolated, has its own clinical engine, trained `.joblib` model, and self-learning twin support.

| File | Lines | Key Classes / Functions | Domain |
| :--- | :---: | :--- | :--- |
| `src/disease_branches/branch_definitions.py` | 259 | `DiseaseBranchType`, `DiseaseBranchMeta`, `get_branch_meta` | Enum & metadata for all 5 branches |
| `src/disease_branches/pcos_engine.py` | 622 | `PCOSAssessmentResult`, `PCOSEngine` | PCOS & Reproductive-Endocrine (Rotterdam criteria) |
| `src/disease_branches/endometriosis_engine.py` | 936 | `EndometriosisAssessmentResult`, `EndometriosisEngine` | Endometriosis & Adenomyosis pelvic pain |
| `src/disease_branches/diabetes_engine.py` | 405 | `DiabetesAssessmentResult`, `DiabetesEngine` | Type 2 Diabetes & Cardiometabolic |
| `src/disease_branches/autonomic_pots_engine.py` | 378 | `POTSAssessmentResult`, `AutonomicPOTSEngine` | POTS & Autonomic Dysregulation |
| `src/disease_branches/thyroid_engine.py` | 371 | `ThyroidAssessmentResult`, `ThyroidEngine` | Thyroid & Basal Metabolism |
| `src/disease_branches/branch_self_learning_twin.py` | 278 | `BranchTwinState`, `BranchSelfLearningTwin` | Per-branch self-learning digital twin |
| `src/disease_branches/isolated_branch_store.py` | 359 | `IsolatedBranchStore` | Isolated per-patient, per-branch SQLite/JSON storage |
| `src/disease_branches/train_branch_models.py` | 664 | `load_real_*_cohort`, `train_*_models` | Real-data training suite for all 5 branches |

---

## 2. Disease Modules & Advanced AI Engines (`src/disease_modules/`)

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/disease_modules/base.py` | 94 | `DiseaseModule` | Base API for V8.3 disease modules |
| `src/disease_modules/registry.py` | 98 | `ModuleInfo`, `DiseaseModuleRegistry` | Registry for disease modules |
| `src/disease_modules/pcos.py` | 410 | `PCOSModule` | Core PCOS research module |
| `src/disease_modules/pcos_ai_inference.py` | 843 | `PCOSAIPredictor`, `run_benchmark_cases`, `main` | PCOS/PCOD ensemble inference & CLI evaluator |
| `src/disease_modules/pcos_complications.py` | 141 | `PCOSComplicationContextEngine` | PCOS/PMOS complication context |
| `src/disease_modules/pcos_healing.py` | 504 | `ComplicationDomain`, `HealingTrajectoryResult`, `PCODComplicationsAndHealingEngine` | Longitudinal remission / healing trajectory |
| `src/disease_modules/pmos_predictor.py` | 452 | `PMOSPredictionResult`, `predict_pmos`, `predict_pmos_from_profile` | PMOS clinical & physiological predictor |
| `src/disease_modules/autonomic.py` | 249 | `AutonomicModule` | Autonomic / stress regulation module |
| `src/disease_modules/cardiometabolic.py` | 237 | `CardiometabolicModule` | Cardiometabolic risk module |
| `src/disease_modules/sleep.py` | 273 | `SleepModule` | Sleep / circadian health module |
| `src/disease_modules/ultrasound_cv_ai.py` | 435 | `DetectedFollicle`, `UltrasoundAnalysisResult`, `UltrasoundFollicleAnalyzer` | Computer Vision follicle detection on ultrasound |
| `src/disease_modules/xai_explainer.py` | 365 | `FeatureContribution`, `XAIExplanationResult`, `XAIExplainer` | SHAP feature attribution & explainability |
| `src/disease_modules/counterfactual_recourse.py` | 381 | `RecourseAction`, `CounterfactualRecourseResult`, `CounterfactualRecourseEngine` | XAI 2.0 DiCE counterfactual recourse |
| `src/disease_modules/hormonal_neural_ode.py` | 318 | `HormonalSimulationResult`, `HormonalNeuralODE` | Biology-informed hormonal Neural ODE simulator |
| `src/disease_modules/longitudinal_forecaster.py` | 231 | `NextMensesForecast`, `LongitudinalHorizonResult`, `LongitudinalForecaster` | Survival analysis & menses forecasting |
| `src/disease_modules/cycle_forecaster.py` | 290 | `CyclePhasePrediction`, `CycleForecaster` | Ovulation & menstrual cycle phase forecasting |
| `src/disease_modules/multimodal_ai.py` | 356 | `MultimodalInferenceResult`, `MultimodalAIEngine` | Multimodal fusion AI inference (V9.5) |

---

## 3. Training, Evaluation, Fusion & Rules

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/train_models.py` | 361 | `build_augmented_training_dataset`, `main` | Train & export PCOS detection + complication models |
| `src/train_multi_disease.py` | 471 | `load_real_pcos_data`, `train_and_evaluate_multi_disease` | Multi-disease clinical screening training |
| `src/predict_pcos.py` | 15 | CLI wrapper | Quick CLI for `pcos_ai_inference.py` |
| `src/evaluation/honest_eval.py` | 1132 | `verify_real_data_provenance`, `check_insufficient_data_abstain`, `compute_expected_calibration_error`, `calculate_clinical_metrics`, `compute_bootstrap_confidence_intervals`, `evaluate_gate_verdict` | **V10.0 Honest, Leakage-Free Clinical Evaluation Pipeline** |
| `src/endo_twin/uncertainty/general_uncertainty.py` | 362 | `ConformalPredictionResult`, `ConformalClinicalClassifier`, `GeneralUncertaintyModel` | MAPIE conformal prediction & calibrated uncertainty |
| `src/fusion/multimodal_fusion.py` | 359 | `FusionFeature`, `FusionContext`, `FusionResult`, `FusionEngine` | Multimodal physiological + clinical fusion |
| `src/explainability/explanation_engine.py` | 167 | `ExplanationEngine` | Human-readable clinical explanation builder |
| `src/core/clinical_rules.py` | 564 | `ClinicalRuleResult`, `ClinicalRuleEngine`, `ClinicalRulePredictor` | Clinical guideline rule engine for secondary conditions |
| `src/synthetic_for_testing/synthetic_cohort_generator.py` | 269 | `SyntheticCohortMetrics`, `SyntheticCohortGenerator` | Synthetic cohort generator (testing only — never mix into real eval!) |
| `src/utils/online_data_fetcher.py` | 977 | `OnlineDataFetcher` | Real clinical dataset ingestion pipelines |

---

## 4. Disease Model Plugin Adapter (`disease_models/chrono_pcos/`)

- `disease_models/chrono_pcos/manifest.py` — Model metadata
- `disease_models/chrono_pcos/model/chrono_pcos_model.py` — `ChronoPCOSDiseaseModel`, `get_chrono_pcos_model`
- `disease_models/chrono_pcos/model/real_pcos_model_adapter.py` — `RealPCOSModelAdapter` (loads real `.joblib` artifacts)
- `disease_models/chrono_pcos/features/pcos_features.py` — `PCOSFeatures`
- `disease_models/chrono_pcos/chrono_metabolic/pcos_chrono_metabolic.py` — `PCOSChronoMetabolic`
- `disease_models/chrono_pcos/ultrasound/pcos_ultrasound.py` — `PCOSUltrasound`
- `disease_models/chrono_pcos/reports/pcos_reports.py` — `PCOSReportGenerator`

---

## 5. Saved Model Artifacts (`models/`)

- **Disease Branches (`models/disease_branches/`)**:
  - `pcos_rotterdam_ai.joblib`, `endometriosis_ai.joblib`, `diabetes_ai.joblib`, `pots_ai.joblib`, `thyroid_ai.joblib`
  - `models_manifest.json`
- **Trained Ensembles (`models/trained/`)**:
  - `pcos_ensemble_v9.joblib`, `multi_disease_ensemble_v9.joblib`
  - `model_manifest.json`, `multi_disease_manifest.json`, `honest_eval.json`
  - `calibration_tier_a.png`, `calibration_tier_b.png`, `calibration_tier_c.png`
