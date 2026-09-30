# ENDO-TWIN NEXUS — Physiological Modeling & Self-Learning Architecture

## 1. Core Philosophy: Sense • Model • Predict • Personalize

Traditional health assessment compares an individual against broad population averages (e.g., standard heart rate cutoffs of 60–100 bpm). However, endocrine disorders like PCOS exhibit significant heterogeneity across individuals.

**ENDO-TWIN NEXUS** employs an individual-first paradigm:
1. **Sense:** Continuously capture multi-channel physiological streams (analog PPG, GSR, DS18B20 skin temperature, 3-axis motion).
2. **Model:** Construct a personalized digital twin representing the patient's individual baseline and circadian distribution.
3. **Predict / Estimate:** Evaluate incoming observations as deviations ($Z$-scores) relative to the patient's own baseline rather than arbitrary population norms.
4. **Personalize:** Continuously adapt baseline parameters through an online, quality-gated calibration layer.

---

## 2. Multi-Tier Model Architecture

```
┌────────────────────────────────────────────────────────┐
│                   Global Prior Model                   │
│   (Population bounds, physiological plausibility limits)│
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│         Patient-Specific Adaptation Layer             │
│    (Welford online statistics: μ, σ², hourly diurnal)  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│             Quality-Gated Observation Stream           │
│        (Signal quality ≥ 0.45, USABLE gating)          │
└────────────────────────────────────────────────────────┘
```

### A. Global Prior Model
Defines physiological boundaries and baseline priors (e.g. resting heart rate between 40 and 180 bpm, skin temperature between 25°C and 42°C) to prevent noise artifacts from destabilizing personal models.

### B. Patient-Specific Calibration Layer (`PersonalAdaptiveModel`)
* Uses **Welford's Algorithm** for single-pass online computation of mean and variance without buffering gigabytes of historical time-series data.
* Implements exponential weighting ($\alpha = 0.05$) to gradually adapt to physiological shifts over weeks while maintaining stability against acute anomalies.
* Tracks hourly circadian distribution to differentiate nocturnal resting recovery from daytime activity.

### C. Quality-Gated Baseline Capture (`BaselineCapture`)
* Before establishing a patient baseline, the system requires at least **60 seconds of valid, live observations** (minimum 60 accepted windows).
* Signal quality must satisfy $Q \ge 0.45$ and pass status checks (no saturated ADC or missing channels).
* **Strict Separation Rule:** Synthetic showcase / demo data is explicitly excluded from baseline calculations ($source \neq \text{"demo"}$).

---

## 3. Strict Patient Isolation

Patient data is strictly partitioned at both the file storage and database levels:
* SQLite tables enforce foreign key scoping (`patient_id`).
* Cross-patient queries are prohibited. Patient A's baseline model parameters are never combined with or affected by Patient B.
* Each patient has independent:
  - Patient ID & Anthropometric Profile
  - Baseline Statistical Envelope ($\mu, \sigma$)
  - Ingested Observation Count
  - Longitudinal Session History
  - Diagnostic Screening Reports

---

## 4. Scientific Terminology & Safety Guardrails

This is a **research and innovation prototype**, NOT an FDA/CE-cleared diagnostic medical device.

### Required Terminology:
* ✅ *Risk estimation / risk screening support*
* ✅ *Longitudinal trend / baseline deviation*
* ✅ *Physiological pattern / autonomic anomaly*
* ✅ *Model estimate / research prototype*
* ❌ *Never claim to diagnose PCOS/PCOD*
* ❌ *Never prescribe or recommend medication*
* ❌ *Never replace a qualified healthcare professional*
