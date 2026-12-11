# ENDO-TWIN NEXUS — UI Master Audit

## Scope

Audit target: `ui/endo-twin-nexus-professional-redesign`.

The repository is a multi-surface research platform: PySide6 desktop workstations, native Kotlin/Compose Patient and Doctor Android clients, a static research website, launcher/control-center tooling, and hardware/network workflows.

## Product-wide constraints

- Preserve the canonical CP2 packet contract and parser.
- Preserve DEMO/LIVE separation and provenance labels.
- Preserve patient-scoped data access and research-only wording.
- Do not invent unavailable sensors or clinical validation.
- Keep ESP8266, ESP32-S3 and Mega hardware identities explicit where relevant.
- Do not rewrite scientific/core/data architecture merely to change presentation.

## UI surfaces

| Surface | Technology | Primary UX role | Current direction |
|---|---|---|---|
| Doctor Workstation | PySide6/Qt | Dense research/clinical workspace | Light clinical shell, navy rail, compact data panels |
| Patient Workstation | PySide6/Qt | Personal longitudinal view | Same semantic tokens, lower cognitive load |
| Patient Android | Kotlin + Compose | Personal mobile companion | Mobile-native, calm, patient-scoped |
| Doctor Android | Kotlin + Compose | Mobile research/clinical companion | Dense but touch-safe |
| Website | HTML/CSS/JS | Public research/product explanation | Product-grade research site |
| Launcher | PySide6 | Engineering control center | Explicit command/build state |
| Hardware UX | Desktop + Android | Device setup/diagnostics | Device-first, truthful availability |

## Required information architecture

Desktop primary navigation: Overview, Patients, Live Monitor, Analysis, Research, Hardware, Models, Reports, Studies, Data, Settings, Diagnostics.

Mobile navigation must prioritize the user's task instead of mirroring the desktop sidebar. Secondary functions belong in contextual navigation/drawers/bottom sheets.

## Reusable component inventory

MetricCard, StatusBadge, DeviceCard, SensorCard, ConnectionBadge, SignalQuality, MiniTrend, FullTimeSeriesChart, WaveformChart, PatientRow, PatientHeader, Timeline, ActivityFeed, DataTable, FilterBar, SearchBox, EmptyState, LoadingState, ErrorState, ConfirmationDialog, BottomSheet, Toast, Tooltip, SectionHeader, Breadcrumbs, Tabs, CommandPanel, HealthIndicator, ProvenanceBadge.

## Visual debt identified

- Older website copy still contains legacy CHRONO-PCOS/V8.3-era references in deep sections.
- Website header/hero need a stricter product hierarchy and less generic marketing-card behavior.
- Some desktop helpers still contain legacy dark/purple pill semantics even though the workstation is light.
- Android themes need explicit semantic tokens for surface hierarchy, state, provenance and compact controls instead of relying only on Material defaults.
- Launcher status presentation must remain tied to actual process exit state; visual polish must not mask build failures.
- Hardware UI needs a single sensor availability vocabulary: Present, Connected, Streaming, Quality, Last Value, Error, Unavailable.

## Files to preserve unless a concrete UI reason exists

Scientific core, database, CP2 parser/network readers, model registry, acquisition services, test fixtures, protocol code and safety/guardrail logic.

## Validation checklist

- Python syntax/import checks
- Existing pytest suite
- Patient Gradle build when Android SDK/JDK are available
- Doctor Gradle build when Android SDK/JDK are available
- Website static checks/browser smoke test
- Launcher startup/command exit-state verification
- Hardware protocol/CP2 parser compatibility checks
- Responsive review at 320/375/390/430/768/1024/1280/1440/1920 widths

## Audit conclusion

The redesign should be treated as a product-system implementation, not a palette swap. The common semantic layer is now the contract for subsequent screen-level work.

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
