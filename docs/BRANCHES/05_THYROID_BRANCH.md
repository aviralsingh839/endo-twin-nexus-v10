# Clinical Disease Branch 05: Thyroid Disorders & Basal Metabolism

## 1. Clinical Overview & Scope
- **Branch ID**: `thyroid`
- **Clinical Domain**: Neuroendocrinology, Thyroid Axis & Basal Cellular Metabolism
- **Clinical Protocols**: Barnes Basal Body Temperature (BBT) Protocol, American Thyroid Association (ATA) Hypothyroidism Guidelines
- **Primary Biomarkers**: Morning Basal Body Temperature (BBT Nadir), Serum Thyroid Stimulating Hormone (TSH), Free Triiodothyronine (Free T3), Free Thyroxine (Free T4), FT3:FT4 Peripheral Conversion Ratio, Resting Metabolic Rate (RMR), Levothyroxine Ingestion Latency (Minutes to Food)

## 2. Mathematical Modeling & Algorithms
### Barnes Basal Body Temperature (BBT) Protocol
A clinical screening method evaluating uncoupled cellular heat production:
1. Basal axillary or dermal temperature is recorded immediately upon waking before physical movement, speaking, eating, or drinking.
2. **Clinical Interpretation**:
   - Optimal euthyroid morning nadir: $36.4^\circ\text{C} - 36.8^\circ\text{C}$ ($97.6^\circ\text{F} - 98.2^\circ\text{F}$).
   - Suspected hypometabolic / hypothyroid state: Morning $\text{BBT} < 36.4^\circ\text{C}$ ($<97.5^\circ\text{F}$).
   - Hypermetabolic / hyperthyroid state: Morning $\text{BBT} > 37.0^\circ\text{C}$ ($>98.6^\circ\text{F}$) in the absence of infectious fever.

### Free T3 : Free T4 Peripheral Conversion Kinetics
Evaluates hepatic and renal deiodinase enzyme efficiency ($5^\prime$-deiodinase DIO1/DIO2):
$$\text{Conversion Ratio} = \frac{\text{Free T}_3\text{ (pg/mL)}}{\text{Free T}_4\text{ (ng/dL)} \times 10}$$
- Optimal conversion range: $0.25 - 0.38$.
- Impaired peripheral conversion (T4 accumulation, cellular T3 deficit): Ratio $<0.25$.
- Accelerated conversion / thyrotoxicosis: Ratio $>0.45$.

### Resting Metabolic Rate (Katch-McArdle Formula)
Accounts for lean body mass (LBM in kg):
$$\text{LBM} = \text{Weight (kg)} \times \left(1 - \frac{\text{Body Fat } \%}{100}\right)$$
$$\text{RMR}_{\text{euthyroid}} = 370 + (21.6 \times \text{LBM})$$
When hypothyroid or sub-basal BBT is detected, metabolic deceleration is modeled:
$$\text{RMR}_{\text{actual}} = \text{RMR}_{\text{euthyroid}} \times \left(1 - 0.08 \cdot \frac{\text{TSH} - 4.0}{4.0}\right)$$

### Levothyroxine Bioavailability Chronopharmacology
$$\text{Bioavailability } F = \begin{cases} 
0.80 & \text{if fasting time to meal } \ge 60\text{ min} \\
0.65 & \text{if fasting time to meal } 30-59\text{ min} \\
0.40 & \text{if taken with food / coffee / calcium}
\end{cases}$$

## 3. Self-Learning Personal Twin Parameters
- **Learned Morning BBT Nadir**: Individualized circadian temperature minimum.
- **Learned Thermal Conversion Slope**: Degree of metabolic rate increase per mcg of thyroid hormone replacement.
- **Diurnal Thermal Curve Phase**: Peak afternoon metabolic temperature timepoint (typically 15:00–17:00).

## 4. Workstation Interfaces
- **Patient App**: Morning BBT logging card, Barnes thermal status indicator, levothyroxine fasting alarm, and daily RMR target.
- **Doctor Workstation**: 24-hour diurnal circadian temperature trajectory, FT3:FT4 peripheral deiodinase conversion tracking, and synthetic hormone dosing titration.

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
