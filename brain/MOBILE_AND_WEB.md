# Mobile (Android) & Web Patient Portal

> **DO NOT GLOB `android/`** — it has 2,047 files (mostly Gradle/KSP build artifacts). Use the exact `.kt` paths below.

---

## 1. Android Patient App (`android/patient/`)

Stack: Kotlin, Jetpack Compose, Room DB, BLE GATT, Wi-Fi TCP.

| File | Purpose |
| :--- | :--- |
| `android/patient/app/src/main/java/org/chronopcos/patient/MainActivity.kt` | V10.0 Lavender & Pastel dashboard entry point, 5-tab nav, Dark/Light toggle |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/navigation/PatientNavigation.kt` | Compose navigation routes |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/PatientHomeScreen.kt` | Legacy patient dashboard screen |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/SharedUiComponents.kt` | Lavender RingGauge, LiveWaveformCanvas, ShapDriverBar, HonestDisclaimerCard |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/DiseaseBranchesScreen.kt` | All 5 disease branches (PCOS, Endometriosis, Thyroid, Diabetes, POTS) + SHAP + 28-day ODE simulator |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/TrackAndReportsScreen.kt` | 28-day cycle wheel, symptom logger, ultrasound/lab entry, FHIR R4 & summary export |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/WearableAndStudyScreen.kt` | Real ESP32-S3 BLE GATT scanner + Wi-Fi TCP + 3-day study + labeled demo waveform |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/GeminiChatScreen.kt` | Live Gemini AI chat connected to Vercel `/api/chat` with offline fallback & URL settings |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/screens/CloudAccountDialog.kt` | Username/Password cloud login dialog syncing PC self-learned baselines via Render server |
| `android/patient/app/src/main/java/org/chronopcos/patient/ui/theme/EndoTwinTheme.kt` | Velvet Lavender Dark ↔ Pastel Light Material 3 theme + 5 branch accents |
| `android/patient/app/src/main/java/org/chronopcos/patient/ble/EndoTwinBleClient.kt` | Real ESP32-S3 BLE GATT client & binary `NexusPacket` decoder |
| `android/patient/app/src/main/java/org/chronopcos/patient/ble/PatientBleRecorder.kt` | BLE session recorder |
| `android/patient/app/src/main/java/org/chronopcos/patient/wifi/EndoTwinTcpClient.kt` | Wi-Fi TCP client for wearable / bridge |
| `android/patient/app/src/main/java/org/chronopcos/patient/network/GeminiChatClient.kt` | HTTP client for Vercel `/api/chat` Gemini proxy + offline fallback |
| `android/patient/app/src/main/java/org/chronopcos/patient/network/CloudSyncClient.kt` | HTTP client for `https://endo-twin-nexus-v10.onrender.com` (auth, baseline sync, server-side 5-branch compute) |
| `android/patient/app/src/main/java/org/chronopcos/patient/export/FhirExportBuilder.kt` | Local-first FHIR R4 JSON Bundle & clinician summary builder |
| `android/patient/app/src/main/java/org/chronopcos/patient/data/database/PatientDatabase.kt` | Room local SQLite v4 (`symptom_logs`, `cycle_entries`, `branch_assessments` + existing tables) |
| `android/patient/app/src/main/java/org/chronopcos/patient/data/model/PatientModels.kt` | Data entities & models |
| `android/patient/app/src/main/java/org/chronopcos/patient/data/repository/PatientRepository.kt` | Data repository |
| `android/patient/app/src/main/java/org/chronopcos/patient/study/PublicStudyService.kt` | 3-day public wearable study service |

---

## 2. Android Doctor App (`android/doctor/`)

| File | Purpose |
| :--- | :--- |
| `android/doctor/app/src/main/java/org/chronopcos/doctor/MainActivity.kt` | Doctor app entry point |
| `android/doctor/app/src/main/java/org/chronopcos/doctor/data/model/DoctorModels.kt` | Doctor data models |
| `android/doctor/app/src/main/java/org/chronopcos/doctor/ui/theme/EndoTwinTheme.kt` | Doctor app theme |
| `android/doctor/app/src/main/java/org/chronopcos/doctor/wifi/EndoTwinTcpClient.kt` | LAN TCP client to desktop bridge |

> Note: `android/patient_app/` and `android/doctor_app/` also exist as directory wrappers/configs — check before editing build scripts.

### Android Commands
- Setup SDK/deps: `./setup_android.sh`
- Build APKs: `./build_apks.sh`

---

## 3. Patient Web Portal (`website/`)

Static HTML/CSS/JS portal served locally.
- `website/index.html` — Portal markup
- `website/script.js` — Client logic & interactivity
- `website/style.css` — Styling
- `website/assets/` — Disease banners (`pcos_banner.png`, `endometriosis_banner.png`, `diabetes_banner.png`, `autonomic_pots_banner.png`, `thyroid_banner.png`)
- Launch: `./LAUNCH/WEBSITE.sh` (or `./launchers/WEBSITE.sh`)
- Test: `pytest tests/test_website_portal.py`

---

## 4. Interactive Project Showcase Website (`showcase/`)

Editorial-engineering interactive project website (zero external runtime dependencies; **Lavender & Pastel** feminine palette with Velvet Lavender ↔ Pastel Light toggle).
- `showcase/index.html` — Split-curtain intro, chat-first Q&A hero, PCB X-ray specimen + stickers, tilted lavender-rose marquee, 2D gravity stress test (`#lab`), V10.0 honest eval matrix, orbital pipeline, 5 disease branches + Rotterdam 2023 matrix, **03B Trust Challenge Mini-Game (`#trust-game`)**, **03C Myth-Buster Flashmenu (`#myth-flash`)**, interactive Twin Simulator & Ultrasound CV demo (`#lab-sim`), horizontal platform rail, synthetic ESP32-S3 scope, 3D contact cube, bench console (`<dialog>`), and pastel falling-letter physics footer
- `showcase/style.css` — Full responsive Lavender & Pastel styling (`html.pastel-light` mode, 3D flip flashcards, motion/physics system, `prefers-reduced-motion` compliant)
- `showcase/script.js` — Vanilla JS interaction, canvas/physics engine, theme toggle, 3-round Trust Challenge game, 8-card Myth-Buster Flashmenu, live Gemini proxy chat (`/api/chat`) with automatic offline in-browser ML chatbot fallback
- `showcase/server.py` — Zero-dependency Python HTTP server + Gemini API proxy (`GET /api/chat/status`, `POST /api/chat`; loads `GEMINI_API_KEY` from env or git-ignored `.env`)
- `showcase/api/chat.js` — Zero-dependency Vercel Serverless Function for `/api/chat` (deploy with Vercel Root Directory = `showcase`; paired with `showcase/.vercelignore`)
- `showcase/chatbot_model.js` — Exported TF-IDF + Logistic Regression weights trained on `data/chatbot_qa/endo_twin_qa_10k.jsonl` (17 intents, zero runtime deps; used as offline fallback)
- `showcase/assets/` — Self-contained copies of all 5 disease branch banners
- `showcase_backup/` — Preserved backup of the original dark-orange showcase website
- Launch: `./LAUNCH/SHOWCASE.sh` (runs `showcase/server.py`)
- Test: `.venv/bin/pytest tests/test_showcase_website.py`

| `android/patient/.../extensions/ResearchExtensionsScreen.kt` | ENDO_EXT research screen (ExtFlag const), QualityGate port, linked from Home |
| ExtBuffer in ResearchExtensionsScreen.kt fed from EndoTwinBleClient sample tap → live signal-quality card |
