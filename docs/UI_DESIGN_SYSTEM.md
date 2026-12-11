# ENDO-TWIN NEXUS UI Design System

## Design intent

Clinical, research-grade, precise, calm, technical and information-dense. The system deliberately avoids neon, gradients, glassmorphism, giant cards, excessive shadows and decorative dashboards.

## Core palette

- Ink: #17212B
- Muted ink: #667483
- Canvas: #F6F8FB
- Surface: #FFFFFF
- Surface alternate: #F9FBFD
- Border: #D8E0E8
- Strong border: #C5CFDA
- Teal: #0B6670
- Teal strong: #167D88
- Deep teal: #0B5962
- Research blue: #315B84
- Research violet: #6D628A
- Success: #237A57
- Warning: #A66A00
- Error: #B33A3A

## Radius policy

- 4px: compact controls
- 6px: buttons, inputs, small badges
- 8px: primary panels
- 10px maximum for large containers
- Pills are reserved for statuses/provenance, not general content containers.

## Spacing

Use a 4px base rhythm: 4, 8, 12, 16, 20, 24, 32, 40.

Desktop content should favor compact 12–20px panel padding. Mobile should favor 12–16dp content padding.

## Typography

Use Inter/Segoe UI/Noto Sans fallback stacks. Titles are bold, but body copy stays regular. Labels use restrained uppercase tracking only for metadata/eyebrows.

## Semantic status

LIVE = teal/green semantic state.
DEMO = amber semantic state.
MEASURED = teal.
DERIVED = blue/violet.
MODEL = violet/blue and always accompanied by provenance.
UNAVAILABLE = neutral gray.
ERROR = red.

Never communicate state by color alone: pair color with text/icon.

## Charts

Use a stable channel palette, meaningful units, timestamps and signal-quality overlays. Avoid decorative pie charts or rainbow palettes. Missing channels remain unavailable rather than being filled with fabricated values.

## Interaction

Hover and pressed states are subtle. Focus rings must remain visible. Motion is short and functional. Reduced-motion preferences must be respected where the platform supports them.

## Shared surface vocabulary

Every major surface should answer: Where am I? What data am I viewing? Where did it come from? Is it LIVE or DEMO? What is the next useful action?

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
