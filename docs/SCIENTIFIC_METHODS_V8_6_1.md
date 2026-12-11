# ENDO-TWIN V8.6.1 — Scientific Methods & Performance Notes

## 1. Platform boundary

ENDO-TWIN is the general personalized physiological modelling platform.

CHRONO-PCOS is the first disease-specific module.

The platform can acquire and process physiological signals without requiring a disease model. Disease-model outputs are a separate evidence layer.

## 2. Evidence layers

The intended data flow is:

**Sensor / user / image source → provenance → quality → feature extraction → personal baseline → longitudinal context → disease-model gate → model output → uncertainty → report**

The UI exposes this separation so that a derived feature cannot be mistaken for a direct measurement and a model result cannot be mistaken for either.

## 3. PPG, HR and HRV

### Pulse/heart rate

The workstation uses filtered PPG and local peak detection to estimate pulse rate.

The peak detector:
- uses a primed DC blocker to avoid startup transients;
- removes a short warm-up segment from detection;
- robustly centres the waveform using its median;
- uses a noise-scaled threshold;
- uses a refractory period constrained by configured physiological HR bounds;
- rejects implausible inter-beat intervals;
- removes intervals with large local-median deviation.

Candidate peak detection is vectorized with NumPy, reducing Python-level iteration over the full waveform.

### HRV

HRV is more sensitive to timing errors and motion/artifact than simple pulse rate.

V8.6.1 therefore refuses to report RMSSD/SDNN when:
- fewer than 10 clean beat intervals are available; or
- the PPG quality gate is below the stronger HRV threshold.

The displayed HRV is a **PPG-derived pulse-rate-variability feature**, not an ECG-equivalent measurement.

References:
- https://pubmed.ncbi.nlm.nih.gov/29668452/
- https://pubmed.ncbi.nlm.nih.gov/39517723/
- https://pubmed.ncbi.nlm.nih.gov/42655500/

## 4. SpO2

The current SpO2 estimator uses the red/IR ratio-of-ratios as an educational approximation.

It is intentionally:
- quality-gated;
- clearly labelled as research/educational;
- not calibrated to a clinical reference device;
- not suitable for a clinical accuracy claim.

A future validation protocol should use a reference oximeter and pre-specified error metrics.

## 5. Sensor quality

Quality and provenance are independent.

Example:
- A live PPG sample can be **MEASURED** and simultaneously have poor quality.
- A calculated HR can be **DERIVED** and be withheld when the source quality is inadequate.
- A disease result can be **MODEL-INFERRED** only when model evidence gates pass.

Missing values are not replaced with convenient physiological defaults.

## 6. CHRONO-PCOS

The disease module does not treat wearable physiology as a PCOS diagnostic criterion.

The 2023 international guideline describes adult assessment around combinations of ovulatory dysfunction, hyperandrogenism, and polycystic ovarian morphology/appropriately used AMH, with consideration of disorders that mimic PCOS.

For adolescents, the guideline uses both irregular menstrual cycles defined according to time after menarche and clinical/biochemical hyperandrogenism. Ultrasound and AMH are not used for adolescent diagnosis.

The software uses these concepts as an **evidence gate**, not as an automated diagnosis.

When required evidence is absent, CHRONO-PCOS returns an explicit insufficient/unknown state rather than fabricating a risk score.

Reference:
https://www.monash.edu/__data/assets/pdf_file/0003/3379521/Evidence-Based-Guidelines-2023.pdf

Adolescent-specific recommendations:
https://research.monash.edu/en/publications/international-evidence-based-recommendations-for-polycystic-ovary/

## 7. Why the current research index is not a probability

The internal contextual index retains the legacy heuristic structure for research continuity, but V8.6.1 explicitly marks it:

**heuristic / uncalibrated / not a probability**

It must not be compared numerically with clinical prevalence, sensitivity/specificity, PPV/NPV, or diagnostic probability.

Before a future numerical clinical risk score is claimed, the project needs:
- a fixed development cohort;
- patient-level separation;
- locked preprocessing;
- held-out validation;
- external validation;
- calibration;
- confidence intervals;
- prespecified threshold selection;
- subgroup evaluation;
- prospective/temporal validation where feasible.

## 8. Performance / responsiveness

V8.6.1 keeps acquisition and UI work separate:
- packet ingestion is threaded;
- sensor-specific processors operate at intended rates;
- desktop feature updates are throttled to a human-readable cadence;
- PPG peak candidates are found with vectorized NumPy operations;
- UI drawing uses bounded histories so charts cannot grow indefinitely;
- slower channels such as GSR and temperature are not oversampled to transport frequency.

The goal is to reduce latency without inventing extra information.

## 9. Reproducibility

Future studies should freeze:
- model version;
- preprocessing version;
- sensor firmware version;
- sampling configuration;
- inclusion/exclusion rules;
- train/validation/test subjects;
- random seeds;
- software environment.

## 10. Engineering benchmark targets

Useful engineering targets are:
- packet parse/CRC acceptance: deterministic and loss-aware;
- feature update interval: approximately 0.5–1 s on desktop;
- bounded processing queues;
- explicit stale-data state after timeout;
- no unbounded chart memory;
- no silent fallback to fabricated sensor values.

These are software-engineering targets, not clinical accuracy claims.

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
