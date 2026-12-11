# Models — ENDO-TWIN NEXUS V11.0 (Final Engineering Hybrid)

> **Clinical Honesty Policy:** Only the PCOS screening ensemble is reported as a validated ML model (`data/public/PCOS_data.csv`, $N=541$, 5×5 repeated stratified nested CV). Secondary disease branches (Diabetes, Hypertension, Metabolic Syndrome, POTS, Endometriosis, Thyroid) use transparent guideline-anchored clinical decision rules (ADA/AHA/ATA/Rotterdam/rASRM/HRS). **Not a medical device.**

## V11.0 Verified Models & Honest Evaluation Artifacts

- **PCOS Leakage-Free Multi-Tier Ensemble (`models/trained/honest_eval.json`, `models/trained/pcos_ensemble_v9.joblib`)**:
  - Audited via [`src/evaluation/honest_eval.py`](../src/evaluation/honest_eval.py) with `SimpleImputer(strategy="median")` + `StandardScaler()` strictly inside `CalibratedClassifierCV` and per-outer-fold hyperparameter tuning, plus participant-aggregated OOF bootstrap 95% CIs.
  - **Tier A (Wearable + Symptoms, 15 features, zero labs/ultrasound):** ROC-AUC `0.8842` (95% CI `[0.8706, 0.8982]`), PR-AUC `0.7890`, Sens@90%Spec `69.9%`, ECE `0.0318` → **`PASS`**.
  - **Tier B (+ Lab Panel, 22 features):** ROC-AUC `0.8844` (95% CI `[0.8703, 0.8977]`) → **`PASS`**.
  - **Tier C (+ Ultrasound Morphology, 25 features):** ROC-AUC `0.9569` (95% CI `[0.9490, 0.9648]`), ECE `0.0411` → **`PASS`**.
- **Auditable Split-Conformal Uncertainty (`src/endo_twin/uncertainty/general_uncertainty.py`)**:
  - Fail-closed calibration (`ValueError` on insufficient calibration samples), single auditable LAC conformal quantile (`conformal_threshold`), zero synthetic `±half_width` probability intervals, honest marginal coverage under exchangeability.
- **V11 Research Dynamics (`src/research_dynamics/`)**:
  - Non-diagnostic physiological analysis primitives: ENDO-ECHO recovery precision, ENDO-SYNC lagged coupling / Morlet wavelet coherence / EDI, ENDO-FORECAST (Kalman/BOCPD/Ridge VAR), Longitudinal DES, ENDO-QUERY VoI, and A–H participant-grouped nested CV with Bonferroni contrasts.
- **Disease Branch Manifest (`models/disease_branches/models_manifest.json`)**:
  - Authoritative provenance manifest distinguishing validated ML (PCOS) from guideline-anchored clinical decision rules.
- **Offline Website Chatbot Fallback (`models/trained/chatbot_intent_model.joblib`)**:
  - TF-IDF + Logistic Regression trained on `data/chatbot_qa/` (exported to `showcase/chatbot_model.js`).

## Legacy & Transparent Fallback Equations (Preserved Reference)

- **PCOS transparent fallback**: Research-prior weighted sigmoid (`CYCLE 1.20, METABOLIC 0.90, AUTONOMIC 0.60, SLEEP 0.50, CIRCADIAN 0.50, TEMPERATURE 0.35, GLUCOSE 0.35, ACTIVITY 0.30, BP 0.20, INTERCEPT -3.0`) used when clinical data is sparse.
- **Sleep & Stress heuristics**: Formula-based wearable estimations from HR/RMSSD/motion/GSR/temperature Z-scores (approximate, not polysomnography).
- **PPG Quality**: Heuristic + trained soft correction (`amplitude`, `saturation`, `motion_index`).
- **Legacy V8.1 Reference Artifacts**: Preserved read-only under `chrono_pcos_project V8/models/`.

## Validation Status

- **Engineering & Software Verification**: Verified across **42 automated pytest suites** (`tests/test_v11_research_suite.py`, `tests/test_honest_evaluation.py`, etc.).
- **Prospective Clinical Validation**: **NOT ESTABLISHED** — requires IRB-approved prospective multi-center cohort studies (e.g., credentialed `mcPHASES`) before clinical deployment.

## Usage

```python
from src.disease_modules.registry import GLOBAL_REGISTRY
mod = GLOBAL_REGISTRY.create("pcos")
result = mod.predict(shared=shared_features, clinical=clinical_data, history=history)
print(result.explanation)
```

<!-- ENDO-TWIN-V10-SYNC-START -->
---

## V10.0 Live Ecosystem Addendum (Verified Cloud, Mobile, BLE & Gemini Sync)

> **Clinical Honesty Disclaimer:** ENDO-TWIN NEXUS is a **research and risk-screening prototype**. It is **NOT** a medical device, is not clinically validated, and never provides a clinical diagnosis.

| Component | Verified V10.0 Implementation |
| :--- | :--- |
| **Live Showcase & Gemini AI** | `showcase/server.py` (local proxy via `.env`) + `showcase/api/chat.js` (free Vercel serverless `/api/chat` using `gemini-3.5-flash-lite` with automatic offline TF-IDF fallback in `showcase/chatbot_model.js`). |
| **Cloud Sync & Compute Server** | Isolated zero-dependency Python + SQLite server in `cloud_sync_server/app.py` (live on Render at `https://endo-twin-nexus-v10.onrender.com`). Salted PBKDF2-SHA256 auth, strict single-patient isolation, PC self-learned Z-score 5-branch compute, and remote Doctor endpoints. |
| **PC Self-Learning & Doctor Remote** | `src/personal_twin/onboarding.py` (Tab 5: `Cloud Login & Sync`) registers username/password & uploads PC self-learned baselines. `./LAUNCH/DOCTOR_PC.sh` includes **`Open Cloud Remote`** mode (zero USB hardware needed) + embedded `Cloud Patients` tab (`cloud_sync_server/doctor_cloud_widget.py`). |
| **Android V10.0 Patient App** | `android/patient/` (`DIST/android/ENDO_TWIN_NEXUS_Patient_V10.apk`) — Velvet Lavender Dark / Pastel Light Compose UI, all 5 disease branches + SHAP + 28-day ODE simulator, 28-day cycle wheel, symptom logger, FHIR R4 export, Vercel Gemini AI chat, Cloud Sync login, and strict **zero-fake-data** enforcement. |
| **ESP32-S3 40 Hz Real-HR BLE** | `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino` (`ENDO-TWIN-BLE`, 29-byte MTU-negotiated `NexusPacket`, 40 Hz optical PPG, real MAX30102 peak-detected HR/RR with finger-off zeroing, non-blocking DS18B20, 1 Hz env notify; flash with `esp32:esp32:esp32s3:FlashSize=4M,PSRAM=disabled`). |
<!-- ENDO-TWIN-V10-SYNC-END -->
