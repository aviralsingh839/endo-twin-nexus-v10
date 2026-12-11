# ENDO-TWIN V8.6.1 — Live Sensor Processing

## Acquisition

The workstation live path is desktop/workstation_runtime.py.

Arduino $CP / $CP2 packets are accepted only after the existing parser and XOR CRC check succeed.

The canonical firmware sends approximately one workstation packet every 50 ms (about 20 packets/s). This is the PC transport rate; it is not automatically the same as an internal sensor sampling rate.

## Processing path

Packet → CRC/decode → channel checks → filtering → artifact rejection → features → quality → provenance → workstation

### PPG
- DC blocker and exponential smoothing.
- Robust median-centred peak detection.
- Physiological refractory interval.
- IBI range filtering and local-median artifact rejection.
- HR can be withheld at lower quality.
- RMSSD/SDNN require a larger clean interval set and a stronger PPG quality gate.
- PPG-derived variability is labelled as a derived pulse-rate-variability feature, not an ECG measurement.

### SpO2
The existing red/IR ratio-of-ratios estimator is educational/research-only. It is withheld below its quality gate and is not a clinically calibrated oxygen-saturation measurement.

### IMU
Acceleration and gyroscope signals feed the activity/motion processor. Motion is also used as a context signal for PPG quality.

### GSR
GSR is processed at approximately 10 Hz rather than treating a 20 Hz transport packet as new GSR information.

### Temperature
Temperature is processed at approximately 1 Hz and range/validity-gated before a feature is exposed.

## Quality

Quality and provenance are separate.

Examples:
- a live PPG sample may be MEASURED but poor quality;
- HR/HRV may be DERIVED and withheld because the source is unusable;
- a disease result may be MODEL-INFERRED only after its evidence gate passes.

Firmware status bits are surfaced for absent/saturated/error states.

## Update cadence

The processing layer can receive approximately 20 packets/s, while the feature layer emits at a slower cadence for UI stability. This prevents unnecessary repeated model/UI work and keeps chart histories bounded.

## Performance improvements in V8.6.1

- NumPy vectorized peak candidates instead of scanning the waveform entirely in Python.
- Bounded deques for signal history and chart data.
- Slower GSR/temperature channels are not oversampled.
- Feature processing remains off the GUI thread through the reader/session architecture.
- Quality gates short-circuit downstream outputs when source evidence is inadequate.

## Scientific accuracy boundary

Engineering improvements can reduce software artefacts and improve reproducibility, but they do not establish clinical accuracy.

A future clinical validation study would need reference-device comparison, pre-specified protocols, participant-level separation, independent validation, calibration, uncertainty reporting, subgroup analysis, and appropriate statistical confidence intervals.

## References

PPG/ECG HRV agreement and uncertainty:
- https://pubmed.ncbi.nlm.nih.gov/29668452/
- https://pubmed.ncbi.nlm.nih.gov/39517723/
- https://pubmed.ncbi.nlm.nih.gov/42655500/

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
