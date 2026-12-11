# Clinical Disease Branch 04: POTS & Autonomic Dysregulation

## 1. Clinical Overview & Scope
- **Branch ID**: `autonomic_pots`
- **Clinical Domain**: Autonomic Neuroscience, Cardiovascular Hemodynamics & Dysautonomia
- **Diagnostic Criteria**: Heart Rhythm Society (HRS) / American Autonomic Society (AAS) Consensus Criteria for Postural Orthostatic Tachycardia Syndrome (POTS)
- **Primary Biomarkers**: Supine Resting Heart Rate, Active Standing Heart Rate (Minutes 1, 2, 3, 5, 10), Orthostatic Delta HR ($\Delta \text{HR}$), Systolic Blood Pressure Delta ($\Delta \text{SBP}$), Diastolic Blood Pressure Delta ($\Delta \text{DBP}$), Parasympathetic Vagal Tone (RMSSD), Daily Fluid (mL) and Sodium (mg) Intake Adherence

## 2. Mathematical Modeling & Algorithms
### NASA 10-Minute Active Standing Orthostatic Test
A standardized clinical evaluation protocol:
1. Patient rests supine for $\ge 5$ minutes to establish true resting hemodynamic baseline ($\text{HR}_{\text{supine}}, \text{BP}_{\text{supine}}$).
2. Patient stands upright motionless for 10 minutes, with measurements sampled at minutes 1, 2, 3, 5, 7, and 10.
3. **POTS Diagnostic Threshold**:
   $$\Delta \text{HR}_{\text{stand}} = \max_{t \in [1, 10]} (\text{HR}(t)) - \text{HR}_{\text{supine}}$$
   $$\text{Meets Criteria} = (\Delta \text{HR}_{\text{stand}} \ge 30\text{ bpm}) \land (\Delta \text{SBP}_{\text{stand}} \ge -20\text{ mmHg})$$
   *(Note: For adolescents aged 12–19, the threshold is $\ge 40\text{ bpm}$).*
4. **Orthostatic Hypotension Exclusion**:
   If systolic blood pressure drops by $>20\text{ mmHg}$ or diastolic drops by $>10\text{ mmHg}$ within the first 3 minutes, the condition is classified as Classic Orthostatic Hypotension (OH), ruling out primary POTS.

### Parasympathetic Vagal Modulation (RMSSD)
$$\text{RMSSD} = \sqrt{\frac{1}{N-1} \sum_{i=1}^{N-1} (\text{RR}_{i+1} - \text{RR}_i)^2}$$
Monitors rapid vagal baroreflex buffering capacity. Severe vagal suppression ($<20\text{ ms}$) correlates with impending presyncope.

### Hemodynamic Volume Expansion Index
Evaluates daily adherence to salt and water loading protocols:
$$\text{Adherence}\% = \min\left(100, \frac{1}{2}\left[\left(\frac{\text{Water Intake (mL)}}{3000}\right) + \left(\frac{\text{Sodium Intake (mg)}}{5000}\right)\right] \times 100\%\right)$$

## 3. Self-Learning Personal Twin Parameters
- **Learned Supine Resting HR Anchor**: True resting nocturnal and supine heart rate.
- **Learned Orthostatic Delta ($\Delta \text{HR}$)**: Individualized tachycardic response magnitude under typical upright conditions.
- **Vagal Recovery Rebound Constant**: Time constant for parasympathetic reactivation upon return to seated or supine posture.

## 4. Workstation Interfaces
- **Patient App**: Interactive 10-Minute Active Stand test timer, upright time tracker, fluid/salt goal tracker, and presyncope warning radar.
- **Doctor Workstation**: Complete NASA lean hemodynamic timecourse table, SBP/DBP delta checks ruling out OH, and baroreflex sensitivity curves.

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
