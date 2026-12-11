# ULTRASOUND PIPELINE - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview

Keep V8.1 ultrasound pipeline, do not pretend system has large clinically labelled dataset if not.

Extract structured features where possible, maintain provenance.

## Provenance

```
source image
→ preprocessing
→ detected features
→ quality
→ uncertainty
```

If feature cannot be reliably extracted: return UNKNOWN, never invent.

## Quality Gate

- Image quality check first (blur, brightness, etc.)
- If quality too low: withhold features, show banner
- Quality score 0..1

## Structured Features

- Largest cyst (mm): `us_cyst_size_mm` or `cyst_size_mm`
- Ovarian volume (cc): `us_volume_cc` or `volume_cc`
- Morphology: `us_morphology` or `morphology` - string or UNKNOWN

## Provenance Labels

- **CLINICALLY-ENTERED**: User manually enters structured feature (e.g. from radiology report)
- **IMAGE-DERIVED**: System extracts from image via CV (quality-gated, requires validated dataset)
- **UNKNOWN**: Feature not available, stays UNKNOWN by design until validated labelled dataset exists

## Current Status - V8.3

- Quality gate works on real images today
- Structured features UNKNOWN by design until validated, labelled, patient-grouped dataset exists
- Nothing is invented
- Clinically-entered path works: user enters cyst size, marked CLINICALLY-ENTERED, quality 0.85, used in fusion
- Image-derived path: placeholder, returns UNKNOWN unless model exists

## Fusion Integration

```python
fusion_engine.add_ultrasound(ctx, us={
  "cyst_size_mm": 5,
  "source": "CLINICALLY-ENTERED",  # or IMAGE-DERIVED
  "quality": 0.85
})
```

- Group: ultrasound
- Provenance preserved
- Weight: 0.20 if present, normalized with other groups
- Missing ultrasound → weight 0, does not drag estimate down, but absence visible

## PCOS Module Integration

- Ultrasound weight 20% if present
- Explanation includes "Includes clinically-entered ultrasound features" or "Includes image-derived..."
- Domain scores unchanged, but provenance breakdown shows ultrasound influence
- Limitations: "Ultrasound features are UNKNOWN by design until validated labelled dataset exists"

## Safety

- No ultrasound image is converted into diagnosis
- No cyst-rupture prediction exists or is claimed
- Medical safety: PCOS diagnosis requires clinician and Rotterdam criteria
- Every ultrasound feature is research estimate, not measurement unless provenance MEASURED (which ultrasound never is - it's CLINICALLY-ENTERED or IMAGE-DERIVED)

## Testing

- `test_ultrasound_provenance` verifies CLINICALLY-ENTERED vs IMAGE-DERIVED preserved
- Quality gate tested on real images (if available)
- UNKNOWN handling: returns UNKNOWN, never invents

## Future Work

- Need validated, labelled, patient-grouped ultrasound dataset
- Patient-level split (same patient not in train and test)
- Train CV model to extract structured features
- Until then, UNKNOWN by design

## Data Storage

- `data/ultrasound/` - images and structured features, labelled REAL or CLINICAL
- HistoryStore: ultrasound_history() rows with cyst_size_mm, volume_cc, morphology, source, quality
- FusionContext: ultrasound group features with provenance

## UI

- Ultrasound tab: shows features, quality, provenance, note about UNKNOWN by design
- Add button: "Add Ultrasound (Clinically Entered)" with cyst size spinbox
- Text: "Image-derived features are UNKNOWN by design until validated labelled dataset exists. This entry is clinically-entered structured feature."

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
