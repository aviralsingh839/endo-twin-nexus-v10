# ENDO-TWIN NEXUS (V10.0) — Two-Speaker Exhibition Script (Aviral & Swapnil)

> **Format:** 20 Slides • **Equal 50/50 Split** (10 slides Aviral, 10 slides Swapnil) • **Total Time:** ~7–8 minutes (+ 2 min live demo)  
> **Side-by-Side Setup:**  
> - **Laptop 1 (Presentation Screen):** Open `ENDO_TWIN_NEXUS_V10_Presentation.html` (press **`F`** for fullscreen, **`→`** to advance with smooth View Transitions).  
> - **Laptop 2 (Live Demo Station):** Doctor Workstation in **Cloud Remote Mode** (`./LAUNCH/DOCTOR_PC.sh` → `Open Cloud Remote`) + Live Vercel Showcase Website.  
> - **In Hand:** ESP32-S3 Wearable Pod (`ENDO-TWIN-BLE`) + Android Phone running **ENDO-TWIN NEXUS V10.0**.

---

## Speaking Balance
- **Aviral (10 slides):** Slides **1, 3, 5, 7, 9, 11, 13, 15, 18, 20** (Vision, Hardware/BLE, Self-Learning, PCOS, Honest Eval, Uncertainty, Privacy, Cloud Sync, Closing)
- **Swapnil (10 slides):** Slides **2, 4, 6, 8, 10, 12, 14, 16, 17, 19** (Clinical Problem, Architecture, Signal Honesty, 5 Branches, XAI 2.0, Benchmarks, Ecosystem, Verification, Ethics, Android V10.0 + 40 Hz BLE)

---

### `[SLIDE 01]` Title — ENDO-TWIN NEXUS (V10.0)
**Aviral:**  
"Good morning, respected judges! Imagine trying to understand an entire 28-day movie by looking at **one single blurry photograph**. That is exactly how women's hormonal health is screened today. I'm **Aviral**, and with my teammate **Swapnil**, we built **ENDO-TWIN NEXUS V10.0** — a Multimodal AI Digital Hormone Twin that combines custom ESP32-S3 wearable hardware, honest explainable AI, an Android app, and remote doctor cloud sync. And right from the start, we want to be scientifically clear: this is a **research and risk-screening prototype, not a medical device**."

---

### `[CLICK → SLIDE 02]` The Clinical Problem
**Swapnil:**  
"Why did we build this? Across India and the world, 1 in 5 women of reproductive age face PCOS, and conditions like Endometriosis, Thyroid dysfunction, Insulin Resistance, and Autonomic POTS often overlap and take **years** to recognize. A single clinic blood test only captures one moment in time—it completely misses overnight heart-rate variability, basal skin temperature shifts, and 28-day cycle rhythms. And even worse, population averages ignore what is normal for *her* body."

---

### `[CLICK → SLIDE 03]` Our Solution — Closed-Loop Digital Hormone Twin
**Aviral:**  
"Our answer is a closed-loop **Personal Digital Hormone Twin**: **Sense → Model → Predict → Personalize**. Instead of comparing a person to a generic textbook chart, ENDO-TWIN learns *her* continuous baseline over days and cycles, flags personal deviations early, and explains *why* — so she and her doctor can have a data-backed conversation much earlier."

---

### `[CLICK → SLIDE 04]` System Architecture
**Swapnil:**  
"Here on the presentation screen is our end-to-end architecture. Physiological signals flow from our **ESP32-S3 wearable** over 40 Hz Bluetooth LE or Wi-Fi into our signal-processing pipeline, local SQLite storage, and Welford self-learning baseline engine. From there, five isolated disease-screening branches feed our Desktop Workstations, Android V10.0 app, Live Vercel Gemini website, and HL7 FHIR R4 clinical exports."

---

### `[CLICK → SLIDE 05]` Custom Hardware & PCB *(Aviral holds up the ESP32-S3 Pod)*
**Aviral:**  
"This is our custom wearable pod built around the **ESP32-S3** — paired with a MAX30102 optical PPG sensor, DS18B20 skin temperature sensor, GSR electrodermal sensor, MPU6050 motion IMU, and optional BME280/BH1750 environmental sensors. We didn't stop at a breadboard: we engineered a fabrication-ready **JLCPCB/LCSC PCB package** with full Gerbers, BOM, and netlist."

---

### `[CLICK → SLIDE 06]` Signal Processing & Hardware Honesty
**Swapnil:**  
"Most student wearables fake smooth numbers even when no sensor is attached. We enforced **strict hardware honesty**. Every packet is CRC-checked, PPG is SNR-quality-gated, and when you lift your finger off our MAX30102 sensor, our ESP32-S3 immediately zeroes out heart rate to a dash (`—`)—**zero fake 72 bpm placeholders, ever**."

---

### `[CLICK → SLIDE 07]` Self-Learning Personal Baselines
**Aviral:**  
"Once real data flows in, our **Welford online adaptive model** and **Bayesian biometric calibrator** learn each patient's personal mean and standard deviation. So if someone's normal resting heart rate is 62 bpm, a sudden rise to 78 bpm is flagged as a meaningful personal Z-score shift—even though 78 looks 'normal' on a generic chart."

---

### `[CLICK → SLIDE 08]` Five Isolated Screening Branches
**Swapnil:**  
"Endocrine disorders rarely happen in isolation. That's why we architected **five completely isolated screening branches**: **PCOS (Rotterdam 2023)**, **Endometriosis**, **Thyroid**, **Type 2 Diabetes / Insulin Resistance**, and **Autonomic POTS** (orthostatic $\Delta\text{HR} \ge 30\text{ bpm}$). Each branch has its own feature space, clinical guardrails, and isolated storage."

---

### `[CLICK → SLIDE 09]` Flagship Branch — PCOS Multimodal Fusion & Ultrasound CV
**Aviral:**  
"In our flagship **PCOS branch**, we fuse wearable circadian and HRV patterns with Rotterdam 2023 clinical biomarkers—cycle length, LH/FSH ratio, AMH, BMI—and even an **OpenCV ultrasound morphology pipeline** that estimates follicle count and ovarian volume, paired with a 28-day cycle and ovulation forecaster."

---

### `[CLICK → SLIDE 10]` Explainable AI (XAI 2.0)
**Swapnil:**  
"Doctors and patients should never have to trust a black box. Every screening index in ENDO-TWIN comes with **SHAP feature attributions** showing exactly which biomarkers drove the score, **DiCE counterfactual recourse** showing gentle lifestyle shifts that improve rhythm stability, and an interactive **28-day Hormonal Neural ODE simulator**."

---

### `[CLICK → SLIDE 11]` Honest ML Validation Protocol
**Aviral:**  
"In AI healthcare, inflated 99% accuracies are usually data leakage. We built a strict **V10.0 leakage-free 5×5 nested cross-validation protocol** where imputation, scaling, and calibration fit *strictly inside each training fold*—and every model must pass a **4-criterion PASS/FAIL clinical gate**."

---

### `[CLICK → SLIDE 12]` Verified Benchmark Results
**Swapnil:**  
"And here are our real, reproducible benchmark numbers on 541 real clinical patients across three tiers—from symptom-only Tier A to full multimodal Tier C—complete with bootstrap 95% confidence intervals, sensitivity, specificity, and Expected Calibration Error. Every number on this slide is cross-checked directly against our `honest_eval.json` audit file."

---

### `[CLICK → SLIDE 13]` Uncertainty & Conformal Calibration
**Aviral:**  
"Even the best AI should know when to say *'I'm not sure.'* Using **MAPIE conformal prediction** and isotonic calibration, our **Uncertainty Gate** wraps every estimate in a transparent confidence band and abstains when signal quality or evidence is too weak—preventing anxiety-inducing false alarms."

---

### `[CLICK → SLIDE 14]` Multi-Platform Software Ecosystem
**Swapnil:**  
"We didn't build just one script—we built a complete synchronized ecosystem: a **Patient Desktop Workstation**, a **Doctor Clinical Workstation** with a 10-Minute Wearable Diagnostic Hub, a **Model Trainer Studio**, our **Android V10.0 Mobile App**, and our interactive **Lavender Web Showcase**."

---

### `[CLICK → SLIDE 15]` Privacy, Security & HL7 FHIR R4
**Aviral:**  
"Health data is deeply personal. ENDO-TWIN is **local-first** with SQLite, salted **PBKDF2-SHA256** authentication, strict single-patient data isolation so Patient A can *never* view Patient B, and one-tap **HL7 FHIR R4 JSON Bundle** export so patients own their data without vendor lock-in."

---

### `[CLICK → SLIDE 16]` Engineering Verification & Test Coverage
**Swapnil:**  
"To prove this isn't fragile demo code, we maintain **39+ automated pytest suites** verifying signal integrity, multi-patient isolation, FHIR R4 schemas, honest evaluation gates, our Gemini proxy, and end-to-end cloud synchronization."

---

### `[CLICK → SLIDE 17]` Clinical Honesty & Ethical Boundaries
**Swapnil:**  
"Equally important to us is scientific ethics. We clearly label every output as a **research screening estimate—not a medical diagnosis**—highlight cohort size limitations, and design every screen around a **human-in-the-loop** clinician workflow."

---

### `[CLICK → SLIDE 18]` Live Cloud Sync, Remote Doctor Mode & Vercel Gemini AI *(Live Demo on Laptop 2!)*
**Aviral:**  
"Now let's show you what makes V10.0 truly real-world ready! Because a patient is at home while her doctor is in a clinic miles away, we built an isolated **Cloud Sync & Server-Compute backend** live on Render. When a patient creates her self-learned profile on PC, she sets a **username and password**. On **Laptop 2 right here**, notice our **Doctor Workstation** is running in **Cloud Remote Mode — with zero USB cables attached**—yet the doctor sees her exact Patient ID, her PC self-learned baseline, and server-computed Z-score screenings. And on our live **Vercel website**, our secret-safe **Gemini 3.5 Flash-Lite** chatbot answers women's health questions live—with an automatic offline ML fallback."

---

### `[CLICK → SLIDE 19]` Android V10.0 App & 40 Hz Real-HR BLE *(Swapnil Demos Phone + Pod!)*
**Swapnil:**  
"And right here in my hand is our native **Kotlin + Jetpack Compose Android V10.0 app** in our Velvet Lavender theme. It has all 5 disease branches, the 28-day cycle wheel, FHIR export, Gemini AI chat, and real **40 Hz Bluetooth LE** streaming from our ESP32-S3 pod. Watch: when my finger is off the MAX30102 sensor, Heart Rate immediately clears to a dash—zero fake numbers. The moment I place my finger on it, real 40 Hz PPG pulses appear, live peak-detected Heart Rate updates, and every 15 seconds those real vitals sync straight to the Doctor Workstation on Laptop 2!"

---

### `[CLICK → SLIDE 20]` Roadmap & Closing
**Aviral:**  
"Phase 1—our verified V10.0 hardware, 40 Hz real-HR BLE, honest AI core, Android app, Cloud Sync, and Vercel Gemini portal—is **complete and live right here**. Phase 2 moves to IRB-approved multi-center prospective wearable validation, and Phase 3 scales open-hardware preventive endocrine care to underserved clinics."

**Swapnil:**  
"Thank you so much for your time! We'd love to answer your questions and let you try the live ESP32-S3 wearable, Android app, and Remote Doctor Workstation yourself!"

---

## Live Feature-by-Feature Demo Playbook (Show EVERY Feature in 3 Minutes)

> **Best Flow:** While **Laptop 1** keeps Slide 20 visible, **Swapnil** holds the **Android Phone + ESP32-S3 Pod** and **Aviral** operates **Laptop 2 (Doctor Cloud Remote Workstation + Vercel Website)**.

### Part A — Android V10.0 Mobile App (All 5 Tabs + Every Feature)

1. **Top Bar & Home Tab (`Home`) — Swapnil:**
   - *Action:* Tap the **Sun/Moon icon** (top-right) to flip **Velvet Lavender Dark ↔ Pastel Light**.
   - *Say:* "Our native Kotlin + Jetpack Compose app supports Velvet Dark and Pastel Light themes, and everything is stored locally in Room SQLite with zero cross-patient mixing."
   - *Action:* Tap the **Cloud Sync card** (or top-right Cloud icon) showing **`@username` + PC Self-Learned Baseline**.
   - *Say:* "The moment a patient logs in with the username and password created on PC, her self-learned personal baseline downloads automatically."

2. **All 5 Disease Branches + Twin Simulator (`Branches`) — Aviral & Swapnil:**
   - *Action:* Tap **Branches** → swipe through the 6 chips: **PCOS**, **Endometriosis**, **Thyroid**, **Diabetes / IR**, **Autonomic POTS**, and **Twin Simulator**.
   - *Swapnil:* "Every single desktop disease branch is right here on Android—with interactive biomarker sliders, a live Ring Gauge, **SHAP feature attribution bars** showing *why* the index moved, and conformal uncertainty bounds."
   - *Action:* Tap **Twin Simulator** and drag the *Sleep Regularity* / *Stress* sliders to show the live 28-day Estradiol & Progesterone ODE curves move.
   - *Aviral:* "And on any branch, tapping **Compute on Cloud Server & Sync to Doctor** sends the values to our live Render server, calculates personal Z-scores against her PC self-learned baseline, and pushes the result straight to the remote Doctor PC!"

3. **Cycle, Symptoms, Ultrasound & FHIR R4 Export (`Track`) — Swapnil:**
   - *Action:* Tap **Track** and click through all 4 sub-tabs:
     - **28-Day Cycle:** Tap a day on the color-coded 28-day phase wheel (Menstrual / Follicular / Ovulatory / Luteal) + BBT log.
     - **Symptoms:** Pick a symptom chip + drag severity (1–10) + Save to SQLite.
     - **Ultrasound & Labs:** Show local ultrasound image attachment + Rotterdam 2023 PCOM threshold checker (all fields start blank—zero fake defaults).
     - **Reports & FHIR:** Tap **Export FHIR R4 JSON Bundle** or **Share Doctor Summary**.
   - *Say:* "Patients own 100% of their data—one tap generates a standards-compliant **HL7 FHIR R4 JSON Bundle** or a clinician summary."

4. **40 Hz Real-HR ESP32-S3 Bluetooth + Auto-Sync to Doctor (`Wearable`) — Swapnil & Aviral:**
   - *Action:* Tap **Wearable** → show **`LIVE MEASURED BLE`** connected to **`ENDO-TWIN-BLE`**.
   - *Swapnil (finger OFF MAX30102):* "Watch closely—no finger on the sensor means Heart Rate immediately shows a dash (`—`). We removed all synthetic waveforms and hardcoded BPMs."
   - *Swapnil (places finger ON MAX30102):* "Now watch the live **40 Hz PPG waveform** appear and real peak-detected Heart Rate + Skin Temp + GSR update—and with **Auto-Send Real BLE Vitals** ON, these exact numbers upload to the Doctor PC every 15 seconds!"
   - *Action:* Briefly tap **Wi-Fi TCP** and **3-Day Study** sub-tabs to show CRC-validated TCP telemetry and 3-day CSV export.

5. **Live Gemini AI Chat (`AI Chat`) — Swapnil:**
   - *Action:* Tap **AI Chat** → tap a quick chip like **"Explain Rotterdam 2023 PCOS"** → show the **`✨ GEMINI AI (GEMINI-3.5-FLASH-LITE) · LIVE`** reply.
   - *Say:* "Zero API keys are stored inside the APK—it calls our secure Vercel `/api/chat` proxy and automatically falls back to an offline knowledge engine if internet drops."

---

### Part B — Desktop Workstations & Live Vercel Website (Laptop 2) — Aviral

6. **Remote Doctor Workstation (`./LAUNCH/DOCTOR_PC.sh` → `Open Cloud Remote`) — Aviral:**
   - *Action:* Point to Laptop 2 showing **Cloud Patients** (zero USB connected!). Click **Refresh Patients** and click the synced patient.
   - *Say:* "Notice there is **no USB cable** on this Doctor PC. Yet from anywhere in the world, the doctor logs in, sees only their linked patients, their exact **Patient ID (`PT-...`)**, PC self-learned baseline, server-computed 5-branch screenings, and the **live ESP32-S3 BLE vitals** Swapnil just measured on the phone!"
   - *Action:* Briefly click **10-Min Diagnostic** and **Model Training** in the left sidebar to show the clinician triage hub and leakage-free CV trainer.

7. **Live Vercel Showcase Website — Aviral & Swapnil:**
   - *Action:* Switch to the browser tab with your live Vercel URL.
   - *Aviral:* "Finally, our public web portal is deployed free on Vercel—anyone can test our **Live Gemini AI chatbot**, flip **Myth-Buster Flashcards**, play the **Trust Challenge Mini-Game**, and inspect our verified V10.0 benchmarks."
   - *Both:* "Would you like to place your finger on the ESP32-S3 pod and see your real pulse stream live to the phone and Doctor PC?"

---

## Quick Judge Q&A Cheat Sheet (Who Answers What)
- **Hardware / ESP32-S3 / PCB / 40 Hz BLE / Cloud Server / Doctor Workstation** → **Aviral**
- **5 Disease Branches / XAI (SHAP & DiCE) / Android V10.0 UI & Tabs / Clinical Ethics** → **Swapnil**

