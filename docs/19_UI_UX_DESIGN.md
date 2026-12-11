# 19 - UI/UX Design - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Consistent Visual Identity
- Patient App: simple friendly, large readable, accessibility-friendly, low complexity, clear explanations, understandable language Data quality Good not raw technical unless advanced, multilingual-ready
- Doctor PC App: professional dense, technical, complete, physiological data raw/filtered PPG HR HRV GSR motion temp quality artifacts visualization time-series, advanced analysis circadian autonomic metabolic fingerprint multimodal AI, ultrasound all V8.3 capabilities, longitudinal comparison, notes, reports professional with disclaimer
- Doctor Android App: mobile review, patient list/search/profiles/recent measurements/trends/screening results/ultrasound/reports/notes/follow-up, not duplicate full PC
- Website: scientific accessible, serious modern scientific avoid excessive animations/fake claims/stock AI doctor/exaggerated promises/100% accurate/fake hospital branding, clean typography/scientific diagrams/clear sections/accessible colors/responsive/mobile/strong identity

## Typography
- Clean sans-serif: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica Neue, Arial
- Logo: ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027) text-based, version accent color
- Headings: bold, letter-spacing -0.5px, primary #0f172a
- Body: line-height 1.6, text #0f172a, muted #64748b
- Code: monospace for packet protocol, architecture preview

## Colors
- Primary: #0f172a (dark slate)
- Secondary: #1e293b (slate)
- Accent: #0ea5e9 (sky blue), strong #0284c7
- Bg: #ffffff, alt #f8fafc
- Border: #e2e8f0
- Green: #10b981 (positive, verified)
- Orange: #f59e0b (warning)
- Red: #ef4444 (negative, limitations)
- Yellow: #eab308 (demo)
- Accessible colors, WCAG contrast

## Icons
Simple emoji or text icons, flow-icon 2rem, flow-arrow 1.5rem muted, no stock AI doctor imagery.

## Navigation
- Header sticky top 0 z-index 100, logo left, nav links right flex wrap
- Nav links: color #cbd5e1, hover white, font 0.9rem
- Tabs: Patient App TabbedPanel Dashboard/Profile/Measurements/Symptoms/Cycle/Results/Find Care, Doctor PC QTabWidget Dashboard/Patients/Physiological/Advanced/Ultrasound/Longitudinal/Reports, Doctor Android similar
- Footer: Class 11 Research, GitHub, disclaimer

## Terminology Consistency
- Sense•Model•Predict•Personalize•Connect tagline
- Research / risk-screening output — not a medical diagnosis disclaimer everywhere
- Established measurement vs derived feature vs experimental research vs ML prediction vs clinical interpretation
- Data quality Good/Moderate/Poor understandable language
- USER-ENTERED vs MEASURED vs MODEL-INFERRED vs CLINICALLY-ENTERED vs IMAGE-DERIVED vs REAL vs SYNTHETIC vs DEMO/SIMULATED labels
- Provider verification verified/pending/unverified/demo never falsely label
- No prescription-drug sales no auto medication no treatment decisions

## Accessibility
Large readable fonts 16sp 18sp 20sp, clear buttons 50dp height spacing 10dp padding, simple navigation, multilingual-ready, offline-first, responsive grid two-col three-col auto-fit minmax 300px, mobile media query max-width 768px.

## No Excessive Animations
Minimal JS smooth scrolling only, no fake medical claims, no exaggerated promises, no 100% accurate, no fake hospital branding.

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
