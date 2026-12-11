# 14 - Care Discovery - ENDO-TWIN NEXUS (V8.6.1 / V9.5 & CBSE 2026–2027)

## Overview
FIND CARE map/list distance/specialty/address/opening hours/services/contact/directions/verification status example Nearby ABC Women's Clinic 1.2km Gynecology Verified [View][Directions]. Provider directory separate from private records.

## Provider Directory
- Separate from private patient records
- Table providers: provider_id, name, type doctor/clinic/lab/supply, specialty, address, latitude, longitude, distance_km, opening_hours, services_json, contact_info, verification_status verified/pending/unverified/demo, is_demo
- Verification statuses: verified/pending/unverified/demo never falsely label real doctor/clinic verified prototype allow demo clearly marked
- Seeded 4 demo providers all demo status is_demo 1 clearly marked Demo Provider
  - Dr Priya Sharma (Demo) 1.2km Gynecology 123 Health Street Mon-Sat 9AM-6PM PCOS Consultation Gynecology Ultrasound demo@example.com +91 90000 00001
  - ABC Women's Clinic (Demo) 2.1km Gynecology & Obstetrics 456 Care Avenue Mon-Sun 8AM-8PM Gynecology Ultrasound Lab Tests PCOS Screening clinic-demo@example.com +91 90000 00002
  - City Diagnostic Lab (Demo) 3.5km Pathology 789 Lab Road Mon-Sat 7AM-7PM Hormone Tests Blood Tests Ultrasound lab-demo@example.com +91 90000 00003
  - Health Monitoring Supplies (Demo) 0.8km Medical Supplies 321 Supply Street Mon-Sat 9AM-9PM Sensor Accessories Monitoring Equipment Menstrual Care supply-demo@example.com +91 90000 00004

## CareDiscoveryEngine
- find_nearby latitude 28.6692 longitude 77.4538 radius 10km type filter doctor/clinic/lab/supply verified_only bool -> List[Provider]
- search query -> List[Provider] name specialty address LIKE
- get_provider_details provider_id -> Provider dict
- get_directions_url from_lat from_lon to_lat to_lon -> OSM https://www.openstreetmap.org/directions?from=lat,lon&to=lat,lon no API key offline-first
- list_by_type -> grouped doctor/clinic/lab/supply
- as_card_text Provider -> card text with View Directions Contact buttons, Demo badge if demo

## Map/List
- Map: would use OSM tiles, offline-first, optional internet for tiles
- List: distance, specialty, address, hours, services, contact, verification
- Directions: OSM directions URL, no API key

## Supply Discovery
- Separate section sensor accessories/monitoring equipment/menstrual-care/general supplies
- No prescription-drug sales, no auto medication, no treatment decisions
- Table supplies: supply_id, name, category sensor/accessory/menstrual/monitoring, description, provider_id, price, availability
- Seeded 5 supplies: MAX30102 450, MPU6050 250, DS18B20 150, Wrist Band 200, Menstrual Care Kit 300
- SupplyDiscoveryEngine: list_supplies category filter, search_supplies query, get_categories -> list categories

## Why Separate?
Provider directory is public info, patient records private, Do NOT upload private health to public website, local-first, offline core works without internet, optional internet provider directory/map/updates/controlled sync.

## Testing
Care discovery search, nearby, directions OSM, list_by_type, supply list/search/categories.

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
