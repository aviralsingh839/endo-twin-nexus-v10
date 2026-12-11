# Clinical Disease Branch 03: Type 2 Diabetes & Cardiometabolic Homeostasis

## 1. Clinical Overview & Scope
- **Branch ID**: `diabetes`
- **Clinical Domain**: Metabolic Endocrinology, Glycemic Regulation & Beta-Cell Dynamics
- **Clinical Guidelines**: American Diabetes Association (ADA) Standards of Medical Care in Diabetes (2024), International Consensus on Time in Range (ATTD)
- **Primary Biomarkers**: Fasting Plasma Glucose (FPG), Postprandial Glucose (PPG), Estimated HbA1c (eA1c), Continuous Glycemic Time-In-Range (TIR), Glycemic Coefficient of Variation (CV%), Fasting Serum Insulin, HOMA-IR, QUICKI

## 2. Mathematical Modeling & Algorithms
### Time-In-Range (TIR) & Glycemic Target Partitioning
Based on 24-hour continuous or multi-point blood glucose readings:
- **TIR (70–140 mg/dL or 70–180 mg/dL)**: Standard target $\ge 70\%$.
- **Time Below Range (TBR < 70 mg/dL)**: Hypoglycemia avoidance target $<4\%$.
- **Time Above Range (TAR > 180 mg/dL)**: Hyperglycemia avoidance target $<25\%$.

### Nathan et al. Estimated HbA1c (eA1c) Consensus
Calculates the expected glycated hemoglobin percentage from mean sensor glucose ($\bar{G}$ in mg/dL):
$$eA1c = \frac{\bar{G} + 46.7}{28.7}$$

### Glycemic Variability (CV%)
Measures stability and glycemic swings:
$$\text{CV}\% = \left(\frac{\sigma_G}{\bar{G}}\right) \times 100\%$$
- Stable glycemic profile: $\text{CV}\% \le 36\%$.
- Volatile / high-risk profile: $\text{CV}\% > 36\%$.

### HOMA-IR & QUICKI Insulin Sensitivity Indices
- **Homeostatic Model Assessment of Insulin Resistance (HOMA-IR)**:
  $$\text{HOMA-IR} = \frac{\text{Fasting Glucose (mg/dL)} \times \text{Fasting Insulin (\mu U/mL)}}{405}$$
  - Normal insulin sensitivity: $<1.0$.
  - Early insulin resistance: $1.0 - 2.5$.
  - Significant insulin resistance: $>2.5$.
- **Quantitative Insulin Sensitivity Check Index (QUICKI)**:
  $$\text{QUICKI} = \frac{1}{\log_{10}(\text{Glucose}) + \log_{10}(\text{Insulin})}$$

### 2-Compartment Postprandial Glucose Clearance ODE
Models the glycemic rise and clearance following a meal:
$$\frac{dG}{dt} = -k_{\text{clear}} (G(t) - G_{\text{fasting}}) + I_{\text{absorption}}(t)$$
$$G(t) = G_{\text{fasting}} + \Delta G_{\text{meal}} \cdot \exp(-k_{\text{clear}} t)$$
Where $k_{\text{clear}} = \frac{\ln(2)}{t_{1/2}}$ represents personal insulin-mediated tissue clearance kinetics.

## 3. Self-Learning Personal Twin Parameters
- **Learned Fasting Glucose Anchor**: Personal calibrated baseline morning glucose.
- **Postprandial Clearance Half-Life ($t_{1/2}$)**: Minutes required to clear $50\%$ of peak meal glucose excursion.
- **Carbohydrate Sensitivity Factor**: Expected glucose spike per gram of carbohydrates consumed.

## 4. Workstation Interfaces
- **Patient App**: Live glycemic TIR donut gauge, 180-minute post-meal clearance projection, and meal impact logger.
- **Doctor Workstation**: Ambulatory Glucose Profile (AGP) summary, HOMA-IR / QUICKI trajectory, and glycemic variability histograms.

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
