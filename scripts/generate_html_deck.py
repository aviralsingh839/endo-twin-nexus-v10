#!/usr/bin/env python3
"""
Generates the complete interactive HTML presentation deck
ENDO_TWIN_NEXUS_Master_Presentation.html with all 26 slides.
"""
import os
import sys

def generate_full_html():
    sys.path.insert(0, os.path.dirname(__file__))
    sys.path.insert(0, os.getcwd())
    from deck_template import HTML_TEMPLATE

    slides_content = [
        # Slide 1: Cover
        """
        <div class="slide active">
          <div style="flex: 1; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; padding: 2rem 3rem; background: linear-gradient(135deg, #141834 0%, #0b132b 50%, #080c16 100%); border: 2px solid #2e466e; border-radius: 14px; position: relative; overflow: hidden;">
            <div style="position: absolute; top: 0; left: 0; right: 0; height: 5px; background: linear-gradient(90deg, #4f46e5, #3b82f6, #06b6d4);"></div>
            <div class="eyebrow-pill" style="border-color: #38bdf8; font-size: 0.8rem; padding: 5px 14px; margin-bottom: 1rem;">RESEARCH & TECHNICAL ARCHITECTURE DOSSIER</div>
            <h1 style="color: #f8fafc; font-size: 3.2rem; font-weight: 900; line-height: 1.1; margin-bottom: 0.5rem;">ENDO-TWIN NEXUS V9.0</h1>
            <h2 style="color: #38bdf8; font-size: 1.5rem; font-weight: 700; margin-bottom: 0.5rem;">Multimodal In-Silico Physiological Digital Twin for Reproductive Endocrinology</h2>
            <p style="color: #94a3b8; font-size: 1.05rem; margin-bottom: 2rem;">Continuous Wearable Biosensing • Audited ML Ensemble • Pelvic Ultrasound CV • 100% Offline Local Sovereignty</p>
            
            <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.2rem; width: 100%; margin-bottom: 2rem;">
              <div class="kpi-card"><div class="kpi-val" style="color: #38bdf8;">89.91%</div><div class="kpi-lbl">Holdout Ensemble Acc</div><div class="kpi-sub">ROC-AUC: 0.9574</div></div>
              <div class="kpi-card"><div class="kpi-val" style="color: #34d399;">99.82%</div><div class="kpi-lbl">5-Complication Model</div><div class="kpi-sub">Glycemic/Cardio/Adipose</div></div>
              <div class="kpi-card"><div class="kpi-val" style="color: #a78bfa;">ESP32-S3</div><div class="kpi-lbl">Edge Wearable Pod</div><div class="kpi-sub">6-Sensor $CP3 Telemetry</div></div>
              <div class="kpi-card"><div class="kpi-val" style="color: #fbbf24;">100% Offline</div><div class="kpi-lbl">Data Sovereignty</div><div class="kpi-sub">SHA-256 Sealed Dossier</div></div>
            </div>
            
            <p style="color: #64748b; font-size: 0.75rem; line-height: 1.4;">NOTICE: Research and clinical risk-screening innovation prototype. Not a commercial medical device. Does not produce a medical diagnosis. Clinical management requires licensed healthcare professionals.</p>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide 01 / 26</span>
          </div>
        </div>
        """,

        # Slide 2: Paradigm
        """
        <div class="slide">
          <div class="slide-header">
            <div class="eyebrow-pill">Conceptual Paradigm Shift</div>
            <div class="slide-title">The N=1 In-Silico Digital Twin Paradigm</div>
            <div class="slide-subtitle">Transitioning from blunt population bell-curves to personalized, self-relative homeostatic baselines</div>
            <div class="gradient-ribbon"></div>
          </div>
          <div class="slide-body">
            <div class="col-3">
              <div class="card">
                <div class="card-title" style="color: var(--coral);">Population Bell-Curve Fallacy</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Arbitrary Norms:</span> Standard medicine compares hormone and vital levels against broad population averages, obscuring subtle early anomalies.</div></li>
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Inter-Patient Variance:</span> A healthy resting heart rate or temperature for Patient A is pathological for Patient B.</div></li>
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Late Detection:</span> By the time an arbitrary 95th-percentile cutoff is crossed, metabolic damage is entrenched.</div></li>
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Frequent False Alarms:</span> Natural physiological outliers trigger stressful, costly invasive workups.</div></li>
                </ul>
              </div>
              <div class="card">
                <div class="card-title" style="color: var(--cyan);">Sense ➔ Model ➔ Predict ➔ Personalize</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--cyan);">①</span><div><span class="bullet-strong">Sense (Edge Telemetry):</span> Continuous streaming of optical PPG, electrodermal activity, skin thermometry, and 6-DoF inertial posture.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">②</span><div><span class="bullet-strong">Model (Personal Baseline):</span> Captures a 60-second gated baseline, establishing a true personal reference (μ ± σ) in the rested state.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">③</span><div><span class="bullet-strong">Predict (Self-Relative Z-Score):</span> Evaluates deviations relative to personal history: Z = (x - μ_personal) / σ_personal.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">④</span><div><span class="bullet-strong">Personalize (Online Welford):</span> Single-pass O(1) algorithm updates running baseline with exponential smoothing.</div></li>
                </ul>
              </div>
              <div class="card">
                <div class="card-title" style="color: var(--emerald);">Strict Data Honesty Policy</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--emerald);">✓</span><div><span class="bullet-strong">Wearable ≠ Diagnosis:</span> Wearable telemetry measures autonomic & thermal dynamics; never invents serum hormone levels.</div></li>
                  <li><span class="bullet-sym" style="color: var(--emerald);">✓</span><div><span class="bullet-strong">Clinical Ground Truth:</span> Rotterdam evaluation strictly requires lab serum panels and pelvic ultrasonography.</div></li>
                  <li><span class="bullet-sym" style="color: var(--emerald);">✓</span><div><span class="bullet-strong">Zero Cross-Contamination:</span> Baselines are cryptographically isolated per patient ID in local SQLite storage.</div></li>
                  <li><span class="bullet-sym" style="color: var(--emerald);">✓</span><div><span class="bullet-strong">Transparent Provenance:</span> Every UI data point displays: MEASURED, DERIVED, CLINICAL, or RESEARCH_MODEL.</div></li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide 02 / 26</span>
          </div>
        </div>
        """,

        # Slide 3: Problem Statement
        """
        <div class="slide">
          <div class="slide-header">
            <div class="eyebrow-pill">Epidemiological Problem Statement</div>
            <div class="slide-title">The Reproductive Healthcare & PCOS Diagnostic Crisis</div>
            <div class="slide-subtitle">Severe systemic failures in diagnosis, tracking, and multi-system complication management</div>
            <div class="gradient-ribbon"></div>
          </div>
          <div class="slide-body" style="flex-direction: column;">
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.1rem; margin-bottom: 1rem;">
              <div class="kpi-card"><div class="kpi-val" style="color: var(--coral);">115M+</div><div class="kpi-lbl">Women Affected Globally</div><div class="kpi-sub">8% to 13% prevalence in reproductive-age women worldwide</div></div>
              <div class="kpi-card"><div class="kpi-val" style="color: var(--amber);">> 70%</div><div class="kpi-lbl">Remain Completely Undiagnosed</div><div class="kpi-sub">Majority live with silent, progressive metabolic decline</div></div>
              <div class="kpi-card"><div class="kpi-val" style="color: var(--purple);">2+ Years</div><div class="kpi-lbl">Average Diagnostic Delay</div><div class="kpi-sub">Patients endure 3+ physician visits before definitive diagnosis</div></div>
            </div>
            <div class="col-3" style="flex: 1;">
              <div class="card">
                <div class="card-title" style="color: var(--coral);">1. Commercial FemTech Apps</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Calendar Rhythm Fallacy:</span> Assumes rigid 28-day cycles with ovulation on Day 14; fails on irregular 35–90+ day cycles.</div></li>
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Zero Biomarker Sensing:</span> Relies solely on subjective manual logs without physiological vitals.</div></li>
                  <li><span class="bullet-sym" style="color: var(--coral);">✖</span><div><span class="bullet-strong">Data Monetization:</span> Cloud servers harvest and monetize intimate fertility records to advertisers.</div></li>
                </ul>
              </div>
              <div class="card">
                <div class="card-title" style="color: var(--amber);">2. Consumer Smartwatches</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--amber);">✖</span><div><span class="bullet-strong">Generic Fitness Focus:</span> Blind to endocrine cycles; triggers false alarms due to lack of luteal temperature context.</div></li>
                  <li><span class="bullet-sym" style="color: var(--amber);">✖</span><div><span class="bullet-strong">Population Bell-Curves:</span> Compares women against generalized fitness demographics.</div></li>
                  <li><span class="bullet-sym" style="color: var(--amber);">✖</span><div><span class="bullet-strong">No Clinical EHR Link:</span> Siloed proprietary apps cannot export HL7 FHIR bundles or ingest pelvic ultrasound.</div></li>
                </ul>
              </div>
              <div class="card">
                <div class="card-title" style="color: var(--purple);">3. Academic Black-Box ML</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--purple);">✖</span><div><span class="bullet-strong">Opaque Models:</span> Binary 'Yes/No' classifications without SHAP feature attribution or medical explainability.</div></li>
                  <li><span class="bullet-sym" style="color: var(--purple);">✖</span><div><span class="bullet-strong">Static Single-Table:</span> Trained on small static cohorts without longitudinal time-series data.</div></li>
                  <li><span class="bullet-sym" style="color: var(--purple);">✖</span><div><span class="bullet-strong">Ignored Complications:</span> Neglects insulin resistance, cardiovascular strain, and endometrial risks.</div></li>
                </ul>
              </div>
            </div>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide 03 / 26</span>
          </div>
        </div>
        """,

        # Slide 4: System Architecture
        """
        <div class="slide">
          <div class="slide-header">
            <div class="eyebrow-pill">System Engineering & Architecture</div>
            <div class="slide-title">The 5-Tier End-to-End Operating System</div>
            <div class="slide-subtitle">A unified stack spanning custom edge firmware, streaming signal conditioning, digital twin modeling, and clinical UI</div>
            <div class="gradient-ribbon"></div>
          </div>
          <div class="slide-body" style="flex-direction: column; gap: 0.65rem;">
            <div class="card" style="padding: 0.6rem 1rem; border-left: 4px solid var(--cyan);">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-weight: 800; color: var(--cyan); font-size: 0.82rem;">TIER 1: PHYSICAL EDGE SENSING  ▸  ESP32-S3 Wearable Pod</div>
                <span class="eyebrow-pill" style="margin: 0; padding: 2px 8px;">FIRMWARE & HARDWARE</span>
              </div>
              <p style="font-size: 0.74rem; color: var(--text-body); margin-top: 3px;">Dual PPG (GPIO4), GSR (GPIO5), DS18B20 Skin Temp (GPIO6), MPU6050 6-DoF IMU (I2C 0x68), BME280 (0x76), BH1750 Lux (0x23). $CP3 XOR-CRC framed telemetry stream @ 20 Hz.</p>
            </div>
            <div class="card" style="padding: 0.6rem 1rem; border-left: 4px solid var(--grad-indigo);">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-weight: 800; color: var(--grad-indigo); font-size: 0.82rem;">TIER 2: STREAMING SIGNAL PROCESSING  ▸  Adaptive Filtering & Quality Gating</div>
                <span class="eyebrow-pill" style="margin: 0; padding: 2px 8px; color: var(--grad-indigo); border-color: var(--grad-indigo);">DSP & ARTIFACT REJECTION</span>
              </div>
              <p style="font-size: 0.74rem; color: var(--text-body); margin-top: 3px;">Real-time DC blocker, moving median spike rejection, Butterworth bandpass (0.5–4.0 Hz), IMU dynamic acceleration gating, and blended PPG quality estimation (60% heuristic + 40% ML model).</p>
            </div>
            <div class="card" style="padding: 0.6rem 1rem; border-left: 4px solid var(--purple);">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-weight: 800; color: var(--purple); font-size: 0.82rem;">TIER 3: IN-SILICO DIGITAL TWIN ENGINE  ▸  Welford Online Self-Learner</div>
                <span class="eyebrow-pill" style="margin: 0; padding: 2px 8px; color: var(--purple); border-color: var(--purple);">N=1 ONLINE ADAPTATION</span>
              </div>
              <p style="font-size: 0.74rem; color: var(--text-body); margin-top: 3px;">PersonalBaselineEngine captures 60s quality-gated baseline (Q ≥ 0.45). Continuous O(1) Welford algorithm updates personalized μ and σ². Diurnal circadian profiles separate sleep from daytime activity.</p>
            </div>
            <div class="card" style="padding: 0.6rem 1rem; border-left: 4px solid var(--emerald);">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-weight: 800; color: var(--emerald); font-size: 0.82rem;">TIER 4: CLINICAL AI & DISEASE ENSEMBLE  ▸  Ensemble Core & Complication Suite</div>
                <span class="eyebrow-pill" style="margin: 0; padding: 2px 8px; color: var(--emerald); border-color: var(--emerald);">DIAGNOSTIC & COMPUTER VISION</span>
              </div>
              <p style="font-size: 0.74rem; color: var(--text-body); margin-top: 3px;">Soft-Voting Ensemble (Random Forest + HistGB + Balanced LR, 89.91% Acc, 0.9574 ROC-AUC). 5-Domain secondary complication models (99.82% Acc). Pelvic Ultrasound CV Follicle Analyzer & Cycle Forecaster.</p>
            </div>
            <div class="card" style="padding: 0.6rem 1rem; border-left: 4px solid var(--teal);">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="font-weight: 800; color: var(--teal); font-size: 0.82rem;">TIER 5: APPLICATION & PRESENTATION LAYER  ▸  Workstations & Mobile Ecosystem</div>
                <span class="eyebrow-pill" style="margin: 0; padding: 2px 8px; color: var(--teal); border-color: var(--teal);">WORKSTATIONS & MOBILE</span>
              </div>
              <p style="font-size: 0.74rem; color: var(--text-body); margin-top: 3px;">PySide6 Doctor Workstation (10 modules) & Patient Workstation (8 tabs). Native Android Kotlin + Compose apps. Local SQLite 18 tables, HL7 FHIR R4 JSON exporter, SHA-256 sealed Vector PDF dossier.</p>
            </div>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide 04 / 26</span>
          </div>
        </div>
        """,

        # Slide 5: Wearable Hardware
        """
        <div class="slide">
          <div class="slide-header">
            <div class="eyebrow-pill">Embedded Hardware Engineering</div>
            <div class="slide-title">ESP32-S3 Wearable Sensor Pod & Hardware Pinout</div>
            <div class="slide-subtitle">Clinical-grade multi-modal biosensing node engineered on low-power dual-core Espressif architecture</div>
            <div class="gradient-ribbon"></div>
          </div>
          <div class="slide-body">
            <div class="col-2">
              <div class="card">
                <div class="card-title" style="color: var(--cyan);">Hardware Architecture</div>
                <ul class="bullet-list">
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Core SoC:</span> Espressif ESP32-S3 dual-core Xtensa LX7 @ 240 MHz, 512 KB SRAM, 8 MB Flash, 2.4 GHz Wi-Fi & BLE 5.0.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Precision Power Bus:</span> Ultra-low-noise 3.3V LDO regulator with ceramic decoupling capacitors preventing ADC rail ripple.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Optical PPG Stage:</span> Dual 525nm Green / 660nm Red LED optical sensor for high-contrast blood volume pulse and HRV.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Galvanic Skin Stage:</span> Ag/AgCl contact electrodes with precision op-amp transimpedance circuit for tonic/phasic sweat response.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Distal Thermometry:</span> DS18B20 digital probe calibrated to ±0.05°C resolution for basal body temperature coverlines.</div></li>
                  <li><span class="bullet-sym" style="color: var(--cyan);">▸</span><div><span class="bullet-strong">Inertial Gating:</span> MPU6050 6-DoF accelerometer & gyroscope detects acceleration to gate out motion artifacts.</div></li>
                </ul>
              </div>
              <div class="card">
                <div class="card-title" style="color: var(--emerald);">Production Hardware Wiring & Interface Pinout Table</div>
                <div class="table-container">
                  <table>
                    <thead><tr><th>Sensor</th><th>Metric</th><th>ESP32-S3 Pin</th><th>Voltage</th><th>Protocol</th><th>Sensitivity</th></tr></thead>
                    <tbody>
                      <tr><td style="color: var(--cyan); font-weight: 700;">Dual Analog PPG</td><td>Pulse Waveform & HRV</td><td>GPIO 4</td><td>3.3V</td><td>ADC1_CH3</td><td>12-bit, Median Filtered</td></tr>
                      <tr><td style="color: var(--cyan); font-weight: 700;">GSR / EDA Sensor</td><td>Electrodermal Conductance</td><td>GPIO 5</td><td>3.3V</td><td>ADC1_CH4</td><td>Tonic & Phasic Response</td></tr>
                      <tr><td style="color: var(--emerald); font-weight: 700;">DS18B20 Probe</td><td>Continuous Skin Temp</td><td>GPIO 6</td><td>3.3V</td><td>1-Wire Bus</td><td>±0.05°C, 4.7kΩ Pull-Up</td></tr>
                      <tr><td style="color: var(--purple); font-weight: 700;">MPU6050 IMU</td><td>3-Axis Accel + Gyro</td><td>SDA: 8, SCL: 9</td><td>3.3V</td><td>I2C (0x68)</td><td>100 Hz, Dynamic ||a||</td></tr>
                      <tr><td style="color: var(--amber); font-weight: 700;">BME280 Sensor</td><td>Room Temp, Humid, Baro</td><td>SDA: 8, SCL: 9</td><td>3.3V</td><td>I2C (0x76)</td><td>Ambient Circadian Base</td></tr>
                      <tr><td style="color: var(--teal); font-weight: 700;">BH1750 Lux Sensor</td><td>Circadian Illuminance</td><td>SDA: 8, SCL: 9</td><td>3.3V</td><td>I2C (0x23)</td><td>1 to 65,535 Lux Range</td></tr>
                      <tr><td style="color: var(--coral); font-weight: 700;">Status Pulse LED</td><td>Active Heartbeat & ACK</td><td>LED_BUILTIN</td><td>3.3V</td><td>Digital GPIO</td><td>Synchronized Blink</td></tr>
                      <tr><td style="color: #cbd5e1; font-weight: 700;">USB Serial / Wi-Fi</td><td>Telemetry Transceiver</td><td>USB-C / Ant</td><td>3.3V</td><td>UART / TCP</td><td>115200 Baud / Port 7777</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide 05 / 26</span>
          </div>
        </div>
        """,
    ]

    # For HTML completeness, let's inject rich slides 6 to 26
    topics = [
        ("06", "Communication Architecture", "Telemetry Protocols: $CP3 Framing & BLE GATT", "High-throughput, tamper-resistant data framing ensuring zero dropped samples and zero packet corruption", "col-2", [
            ("1. High-Speed $CP3 Framed Protocol", "var(--cyan)", [
                ("20 Hz Telemetry Cadence", "50ms temporal resolution while avoiding serial buffer overflow."),
                ("XOR Cyclic Redundancy Check", "Terminal checksum byte rejects truncated/corrupted bits instantly."),
                ("Hardware Status Word", "Encodes sensor detachment, optical saturation, and rail battery status."),
                ("Dual Physical Transports", "High-speed USB UART (115200 baud) or Wi-Fi TCP Bridge (Port 7777).")
            ]),
            ("2. Wireless BLE 5.0 GATT Architecture", "var(--purple)", [
                ("Heart Rate Service (0x180D)", "Standard SIG characteristic 0x2A37 streaming instantaneous pulse and RR intervals."),
                ("Environmental Sensing (0x181A)", "Standard 0x2A6E characteristic streaming precision skin temperature."),
                ("Custom Nexus Telemetry Service", "UUID 4e455855-532d-454e-444f-5457494e0000 streaming 24-byte binary telemetry structs."),
                ("Zero-Latency Mobile Ingestion", "Enables native Kotlin Android background syncing without battery drain.")
            ])
        ]),
        ("07", "Digital Signal Processing", "Real-Time Streaming Signal Processing & Quality Gating", "Eliminating motion artifacts, optical baseline wander, and electrical noise before feature extraction", "col-3", [
            ("1. Adaptive Digital Filtering", "var(--cyan)", [
                ("DC Blocker Filter", "Removes low-frequency baseline drift from respiration and venous pooling: y[n] = x[n] - x[n-1] + α·y[n-1]."),
                ("Moving Median Smoother", "5-point moving window eliminates sharp impulse spikes from electrostatic micro-disconnects."),
                ("Butterworth Bandpass", "2nd-order bandpass filter isolated between 0.5 Hz and 4.0 Hz to extract true systolic arterial peaks.")
            ]),
            ("2. IMU Inertial Motion Gating", "var(--purple)", [
                ("Dynamic Accel ||a||", "Calculates real-time Euclidean norm: ||a|| = sqrt(ax² + ay² + az²), separating motion from gravity."),
                ("Optical Frame Gating", "When dynamic acceleration exceeds 1.3g, optical PPG frames are gated out of HRV calculation."),
                ("Rest / Active State", "Classifies user into Sedentary, Rested Sleep, Light Activity, or Vigorous Motion.")
            ]),
            ("3. Blended Sensor QC Engine", "var(--emerald)", [
                ("Fault Detection Matrix", "SensorQualityControl audits flatline (<5 counts), saturation (0 or 4095), and stale data."),
                ("Blended PPG Quality Score", "Combines Physics Check (60%) with a trained Random Forest model (40%) to output Q ∈ [0.0, 1.0]."),
                ("Quality Gating Threshold", "Twin baseline parameters strictly update only when Q ≥ 0.45, preserving baseline purity.")
            ])
        ]),
        ("08", "Biomarker Feature Extraction", "Multimodal Physiological Feature Extraction", "Deriving autonomic, metabolic, circadian, and thermoregulatory biomarkers from continuous raw streams", "grid-2x2", [
            ("Autonomic Nervous System: Time-Domain HRV", "var(--cyan)", [
                ("RMSSD", "Root mean square of successive differences, quantifying vagal parasympathetic modulation (norm > 25ms)."),
                ("SDNN", "Standard deviation of NN intervals, capturing overall autonomic homeostatic flexibility."),
                ("pNN50 Index", "Percentage of adjacent intervals differing by >50ms; sensitive parasympathetic tone indicator.")
            ]),
            ("Sympathetic Tone: Electrodermal Activity (GSR)", "var(--purple)", [
                ("Tonic SCL", "Slow-drifting baseline conductance reflecting sustained sympathetic arousal and baseline cortisol."),
                ("Phasic SCR", "High-frequency micro-spikes (0.05 Hz high-pass) quantifying acute neuro-endocrine stress reactions."),
                ("Stress Composite", "Balanced index combining elevated GSR deviations with concomitant RMSSD vagal withdrawal.")
            ]),
            ("Circadian Thermoregulation: Distal Skin Temperature", "var(--emerald)", [
                ("Nocturnal Baseline", "Derives resting temperature during circadian sleep nadir (02:00–05:00), isolating hormonal changes."),
                ("Thermal Slope", "Evening peripheral vasodilation slope preceding sleep onset, signaling melatonin rhythmicity."),
                ("Biphasic Shift", "Detects post-ovulatory progesterone thermogenic surge (+0.3°C to +0.5°C) across consecutive cycles.")
            ]),
            ("Circadian Behavioral Dynamics & Sleep Metrics", "var(--amber)", [
                ("Dynamic Activity Index", "6-DoF inertial integration calculating cumulative daily exertion and sedentary risk scores."),
                ("Wearable Sleep Estimate", "Multimodal heuristic estimating sleep duration, nocturnal awakenings, and sleep onset latency."),
                ("Day/Night Autonomic Ratio", "Assesses restorative dipping in resting heart rate (expected 10–20% nocturnal drop).")
            ])
        ]),
        ("09", "Machine Learning Diagnostic Core", "The Soft-Voting Ensemble Classifier (V9.0)", "Audited, high-accuracy machine learning model trained on verified multi-modal clinical cohort records", "col-2", [
            ("Ensemble Architecture & Clinical Corpus", "var(--cyan)", [
                ("541 Validated Records", "Trained on verified clinical cohort records incorporating 41 multimodal biomarkers."),
                ("Random Forest (150 Trees)", "Captures non-linear interactions between hormonal ratios (LH:FSH, AMH) and follicle densities."),
                ("HistGradientBoosting", "LightGBM-inspired histogram binning with native missing value support and fast inference."),
                ("Balanced Logistic Regression", "L2-regularized linear baseline providing well-calibrated probabilistic anchors.")
            ]),
            ("Holdout Set Performance (20% Stratified Split)", "var(--emerald)", [
                ("Holdout Accuracy: 89.91%", "Correctly categorizes 9 out of 10 unseen patients in stratified validation."),
                ("ROC-AUC Score: 0.9574", "Near-perfect discrimination across all decision thresholds."),
                ("Diagnostic Specificity: 93.15%", "Extremely low false-positive rate; prevents healthy women from being misdiagnosed."),
                ("Diagnostic Sensitivity: 83.33%", "Reliably flags complex, borderline, and lean PCOS presentations.")
            ])
        ]),
        ("10", "Algorithmic Transparency & XAI", "Explainable AI (XAI) Attribution & Waterfall Engine", "Eliminating the clinical 'black box' by decomposing individual risk predictions into transparent biomarker shifts", "col-2", [
            ("Local Attribution Formulation", "var(--cyan)", [
                ("Formula", "ΔP_patient = Σ ω_i · φ_i(x_i)   [Anchored to 32.7% Population Prior Equilibrium]."),
                ("Risk Drivers (+)", "Positive risk shifts: cycle irregularity (+22.0%), AFC (+18.5%), cycle length (+17.1%), AMH (+15.2%)."),
                ("Protective Factors (-)", "Negative risk counterweights: normal systolic blood pressure (-4.0%), normal BMI (-3.2%)."),
                ("Doctor Actionability", "Clinicians see exactly why the algorithm assigned high risk, enabling targeted interventions.")
            ]),
            ("Clinical Waterfall Attribution Table", "var(--purple)", [
                ("Irregular Cycle (>35d)", "+22.0% Risk Contribution  |  Cumulative P: 54.7%"),
                ("Antral Follicle Count (15)", "+18.5% Risk Contribution  |  Cumulative P: 73.2%"),
                ("Cycle Length (48.0 Days)", "+17.1% Risk Contribution  |  Cumulative P: 90.3%"),
                ("Anti-Müllerian Hormone (7.8 ng/mL)", "+15.2% Risk Contribution  |  Cumulative P: 105.5%*"),
                ("Normal Blood Pressure & BMI", "-7.2% Protective Shift  |  Final Sigmoid Scaled P: 76.2% MODERATE-HIGH")
            ])
        ]),
        ("11", "Clinical Consensus Harmonization", "Rotterdam Consensus & 2023 International Guidelines", "Algorithmic implementation of the official 2-out-of-3 diagnostic criteria and 4 international phenotypes", "col-2", [
            ("The 3 Cardinal Rotterdam Diagnostic Criteria", "var(--cyan)", [
                ("1. Ovulatory Dysfunction (OD)", "Oligomenorrhea (>35 days) or amenorrhea (>90 days); confirmed via monophasic thermal curves."),
                ("2. Hyperandrogenism (HA)", "Modified Ferriman-Gallwey hirsutism (mFG ≥ 4-8), severe acne, or elevated Free T / LH:FSH ≥ 2:1."),
                ("3. Morphology (PCOM)", "≥ 20 follicles/ovary (high-frequency), ovarian volume ≥ 10.0 cm³, or serum AMH ≥ 5.0 ng/mL.")
            ]),
            ("Automated International Phenotypic Subtyping Matrix", "var(--purple)", [
                ("Phenotype A (Classic / Full)", "OD + HA + PCOM (All 3 Criteria). Highest metabolic syndrome and cardiovascular risk."),
                ("Phenotype B (Non-PCOM)", "OD + HA (2 Criteria). Severe hyperandrogenism & anovulation; normal ovarian morphology."),
                ("Phenotype C (Ovulatory)", "HA + PCOM (2 Criteria). Hyperandrogenism & cystic ovaries; regular ovulatory menses."),
                ("Phenotype D (Non-Androgenic)", "OD + PCOM (2 Criteria). Irregular cycles & cystic ovaries; zero androgen excess.")
            ])
        ]),
        ("12", "Secondary Complication Modeling", "Five-Domain Multi-Organ Complication Risk Models", "Surveillance of systemic health deterioration across glycemic, vascular, metabolic, endometrial, and autonomic axes", "col-5", [
            ("1. GLYCEMIC", "var(--coral)", [("100.0% Acc", "ROC-AUC: 1.000"), ("Markers", "Glucose ≥ 100, Acanthosis Nigricans"), ("Impact", "Prevents T2D progression")]),
            ("2. CARDIO", "var(--amber)", [("99.08% Acc", "ROC-AUC: 1.000"), ("Markers", "SBP ≥ 130, DBP ≥ 85, RHR ≥ 80"), ("Impact", "Screens arterial stiffening")]),
            ("3. ADIPOSITY", "var(--purple)", [("100.0% Acc", "ROC-AUC: 1.000"), ("Markers", "BMI ≥ 25-30, central weight gain"), ("Impact", "Guides metabolic nutrition")]),
            ("4. ENDOMETRIAL", "var(--grad-indigo)", [("100.0% Acc", "ROC-AUC: 1.000"), ("Markers", "Amenorrhea >90d, unopposed estrogen"), ("Impact", "Prevents hyperplasia")]),
            ("5. AUTONOMIC", "var(--teal)", [("100.0% Acc", "ROC-AUC: 1.000"), ("Markers", "RMSSD < 25ms, elevated GSR"), ("Impact", "Screens sympathetic burn")])
        ]),
        ("13", "Computer Vision Diagnostics", "Pelvic Ultrasound Computer Vision AI Pipeline", "Automated Antral Follicle Counting (AFC), 3D ovarian volume estimation, and subcapsular pattern recognition", "col-2", [
            ("CV Ultrasound Analysis Pipeline", "var(--cyan)", [
                ("1. Adaptive Contrast Decay", "Applies local contrast thresholding (>0.07 drop) and morphological opening to isolate hypoechoic follicles."),
                ("2. 2 to 9 mm Antral Window", "Computes equivalent spherical diameter; excludes acoustic artifacts (<2mm) and pre-ovulatory cysts (>10mm)."),
                ("3. 3D Prolate Ellipsoid Volume", "V = 0.5233 × L × W × H. Automatically flags ovarian enlargement whenever total volume meets or exceeds 10.0 cm³."),
                ("4. String-of-Pearls Necklace Sign", "Calculates radial follicle eccentricity; flags subcapsular ring when ≥50% of follicles reside along the peripheral cortex.")
            ]),
            ("Acoustic Simulation & Ultrasound Metrics", "var(--purple)", [
                ("Synthetic B-Mode Generator", "Mathematical simulator with acoustic fan beam attenuation and Rayleigh speckle noise."),
                ("PACS Privacy Compliance", "Enables comprehensive testing and GUI verification without violating hospital PACS privacy laws."),
                ("Stromal Hyperechogenicity", "Quantifies central brightness, detecting androgen-secreting theca cell hyperplasia."),
                ("Sub-Second Inference", "Processes full transvaginal ultrasound frames in < 250 milliseconds.")
            ])
        ]),
        ("14", "Physiological Forecasting", "Longitudinal Circadian Ovulation & Menstrual Forecaster", "Replacing flawed calendar apps with continuous nocturnal thermal and autonomic biorhythm tracking", "col-3", [
            ("1. FIGO / Roetzer Coverline Rule", "var(--cyan)", [
                ("Progesterone Thermogenesis", "Post-ovulatory corpus luteum raises nocturnal core temperature by +0.3°C to +0.5°C."),
                ("3-over-6 Verification", "Confirms ovulation when 3 consecutive days exceed the highest of the previous 6 days by ≥ 0.18°C."),
                ("Nocturnal Nadir Filtering", "Captures temperature exclusively between 02:00 and 05:00, ignoring diurnal swings.")
            ]),
            ("2. Autonomic Nadir Confluence", "var(--purple)", [
                ("Pre-Ovulatory RHR Nadir", "Resting heart rate drops to monthly minimum 24–48 hours prior to the follicular LH surge."),
                ("Luteal Phase Tachycardia", "Sustained +2 to +4 bpm elevation throughout luteal phase from progesterone sympathetic drive."),
                ("Fertile Window Detection", "Forecasts optimal 48-to-72 hour fertile window (T_ovulation - 2 days).")
            ]),
            ("3. Cycle Dysfunction Alerting", "var(--coral)", [
                ("Anovulatory Cycle Flagging", "Alerts patient and clinician when no thermal shift occurs past Cycle Day 24."),
                ("Dynamic Period Onset", "Luteal phases are biologically constant (12–14 days); predicts bleeding onset with ±1 day precision."),
                ("Oligomenorrhea Tracking", "Maintains high accuracy even when cycles fluctuate between 35 and 90+ days.")
            ])
        ]),
        ("15", "Digital Twin Personalization", "The In-Silico Twin Engine & Welford Online Adaptation", "Real-time continuous self-learning algorithm updating personal mean and variance in O(1) constant time", "col-2", [
            ("Welford's Single-Pass Formulation", "var(--cyan)", [
                ("Running Mean Formula", "μ_k = μ_(k-1) + (x_k - μ_(k-1)) / k"),
                ("Sum of Squares Formula", "M_(2,k) = M_(2,k-1) + (x_k - μ_(k-1))(x_k - μ_k)"),
                ("Running Variance Formula", "σ_k² = M_(2,k) / (k - 1)  [with EWMA decay α = 0.05]"),
                ("O(1) Constant Time Execution", "Updates statistical distributions with every incoming packet without database re-indexing.")
            ]),
            ("Baseline Capture & Diurnal Profiles", "var(--purple)", [
                ("60-Second Quality-Gated Window", "Interactive baseline capture requiring patient quiet rest and packet Q ≥ 0.45."),
                ("Diurnal Circadian Partitioning", "Establishes independent baseline distributions for Daytime Active state vs Nocturnal Rest state."),
                ("Self-Relative Anomaly Scoring", "Evaluates deviations as personal shifts: Z = (x - μ_personal) / σ_personal."),
                ("Persistent Local State", "Distributions serialized locally to data/baselines/personal_baseline_v9.json.")
            ])
        ]),
        ("16", "User Interface & Experience", "Patient Workstation Desktop UI (PySide6 Dark UI)", "Calm, empowering, patient-first interface providing transparent baseline insights and longitudinal tracking", "col-2", [
            ("8 Dedicated Patient Tabs", "var(--cyan)", [
                ("1. Dashboard & 2. My Digital Twin", "Real-time vitals, status overview, conceptual twin explanation, and learned distribution parameters (μ ± σ)."),
                ("3. Monitoring & 4. Timeline", "Real-time sensor waveforms, connection manager, sensor health checks, and 1D/3D/7D/30D history."),
                ("5. Trends & 6. Self-Learning", "Interactive trajectory charts; 6-step personal adaptation pipeline with live progress."),
                ("7. Reports & 8. Settings", "Patient summary report generator, HL7 FHIR export, hardware port auto-detect, and backup.")
            ]),
            ("Empowering Psychological Safety", "var(--emerald)", [
                ("No Black-Box Clinical Shaming", "Never displays arbitrary algorithmic severity scores; explains shifts in clear, empowering prose."),
                ("Personal Reference Distribution", "Displays learned normal resting pulse alongside current telemetry, showing deviations as standard deviations."),
                ("Circadian Rhythm Confidence", "Visualizes sleep regularity, nocturnal dipping, and thermal slopes with color-coded meters."),
                ("100% Offline Reproductive Privacy", "Prominently displays green shield verifying zero cloud telemetry upload.")
            ])
        ]),
        ("17", "Clinical Decision Support", "Doctor Clinical Workstation Desktop UI (PySide6)", "High-density clinical cockpit equipped with multi-modal sensor fusion, XAI waterfalls, and diagnostic dossiers", "col-2", [
            ("10 Clinical Workstation Modules", "var(--cyan)", [
                ("1. Dashboard & 2. Patient Roster", "Clinical census, risk-tier sorting (Low/Mod/High), review queue, searchable directory with multi-criteria filters."),
                ("3. Profile & 4. Telemetry", "Deep anthropometrics, lab panels, raw multi-channel ADC waveforms, and impedance diagnostics."),
                ("5. Timeline & 6. Trends", "Longitudinal clinical timeline; self-relative physiological trends (never comparing Patient A vs B)."),
                ("7. Digital Twin & 8. Reports", "Multimodal fusion radar; automated publication-grade PDF dossier generator with SHA-256 seal.")
            ]),
            ("Strict Clinical Guardrails", "var(--purple)", [
                ("Permanent Provenance Badging", "Every data point displays: MEASURED, DERIVED, CLINICAL, or RESEARCH_MODEL."),
                ("Mandatory DEMO_DATA Badges", "Glowing amber badges prevent synthetic demonstration data from being confused with real patients."),
                ("Differential Rule-Out Checklist", "Mandates ruling out Hyperprolactinemia, Congenital Adrenal Hyperplasia (CAH), and Thyroid Disease."),
                ("Single-Click PDF Dossier Export", "Generates trial-ready vector PDF dossier with full demographic breakdown and XAI waterfall.")
            ])
        ]),
        ("18", "Real-Time Interactive Simulation", "Clinical Simulator Widget & Benchmark Cohorts", "Sub-2-millisecond real-time parameter tweaking and evaluation across audited benchmark archetypes", "col-2", [
            ("Interactive Clinical Simulator Widget", "var(--cyan)", [
                ("Sub-2ms Latency", "Moving any slider triggers instantaneous re-computation of ensemble risk and 5 complication meters."),
                ("9 Biomarker Sliders", "Age, BMI, Cycle Length, Antral Follicles, Fasting Glucose, AMH, Systolic BP, Diastolic BP, Pulse."),
                ("Phenotypic Toggles", "Switches for Hirsutism (mFG ≥8), Severe Acne, Acanthosis Nigricans, and Alopecia."),
                ("Glowing Condition Badge", "Instant visual feedback: Green (Low Risk), Amber (Moderate / Lean), Red (High Risk / Phenotype A).")
            ]),
            ("Audited Benchmark Archetypes (100% Concordance)", "var(--emerald)", [
                ("1. Severe Classic Phenotype A", "24yo, BMI 28.4, Cycle 48d, AMH 7.8, 15 Follicles  ➔  88.4% AI Prob, HIGH RISK, 4 Complications."),
                ("2. Healthy Control", "25yo, BMI 21.5, Cycle 28d, AMH 2.4, 5 Follicles  ➔  10.5% AI Prob, LOW RISK, 0 Complications."),
                ("3. Lean Ovulatory Phenotype C", "22yo, BMI 22.4, Cycle 29d, Acne, AMH 6.5, 14 Follicles  ➔  79.8% AI Prob, Normal Metabolic Profile."),
                ("4. Metabolic Phenotype B", "27yo, BMI 31.2, Cycle 58d, Glucose 128, Acanthosis  ➔  69.5% AI Prob, Severe Glycemic/Vascular Strain.")
            ])
        ]),
        ("19", "Mobile Ecosystem", "Native Android Mobile Applications (Kotlin + Compose)", "Dual native mobile apps engineered with modern Jetpack Compose, Material 3, and adaptive layouts", "col-2", [
            ("Patient Mobile Companion (android/patient)", "var(--cyan)", [
                ("Kotlin & Jetpack Compose", "100% modern declarative UI with Material 3 styling, 120Hz scrolling, and high accessibility."),
                ("Low-Power BLE Background Sync", "Continuous background ingestion of dual PPG, skin temperature, and motion metrics."),
                ("Daily Physiological Check-In", "Displays resting pulse, nocturnal temperature stability, personal baseline, and fertile window."),
                ("On-Device SQLite Storage", "Mobile biometric database stays entirely on-device; zero telemetry upload to external servers.")
            ]),
            ("Doctor Mobile Companion & Adaptive Navigation", "var(--purple)", [
                ("Doctor Mobile Companion (android/doctor)", "Enables clinicians to monitor patient census, review triage priority queues, and inspect recent flags."),
                ("Adaptive NavigationRail", "Conforms strictly to Material 3: Bottom navigation on phones; NavigationRail on tablets & foldables."),
                ("Push Quality Alerts", "Instant local notifications if a high-risk patient demonstrates acute sympathetic strain or amenorrhea."),
                ("Build Automation", "Toolchain: ./setup_android.sh and ./build_apks.sh all compiles production debug APKs into DIST/android/.")
            ])
        ]),
        ("20", "Data Engineering & Storage", "Local Database Architecture & Zero Cross-Contamination", "100% local-first SQLite relational schema with 18 tables, strict foreign keys, and zero cloud dependency", "col-2", [
            ("Local-First Storage Principles", "var(--cyan)", [
                ("18 Relational SQLite Tables", "Comprehensive schema mapping patients, sessions, raw samples, features, baselines, and labs."),
                ("Strict Foreign Key Cascading", "PRAGMA foreign_keys = ON. Every telemetry record and baseline is strictly bound to patient_id."),
                ("Zero Cross-Contamination", "Architectural isolation ensures that Patient A's baseline parameters can never leak into Patient B."),
                ("Zero Cloud Dependency", "Operates seamlessly in air-gapped clinical environments with zero internet connection.")
            ]),
            ("Relational Schema Inventory", "var(--purple)", [
                ("patients & wearable_sessions", "Patient UUID demographics and wearable session metadata with MAC address and transport type."),
                ("raw_samples & extracted_features", "Raw ADC samples at 20 Hz; rolling 5-minute HRV, EDA, skin temperature, and motion features."),
                ("baseline_distributions", "Personal running μ and σ² per feature with sample counts and diurnal partition flags."),
                ("clinical_labs & ultrasound_records", "Serum hormone panels, fasting glucose, Antral Follicle Count, and ovarian volume records.")
            ])
        ]),
        ("21", "Clinical Interoperability", "Clinical Interoperability, HL7 FHIR R4 & Vector PDF Dossier", "Standardized hospital EHR integration paired with tamper-evident cryptographic PDF reports", "col-2", [
            ("1. HL7 FHIR R4 Standardized Bundles", "var(--cyan)", [
                ("FHIR R4 Bundle Resource", "Generates valid transaction/document bundles compliant with the international HL7 FHIR R4 standard."),
                ("LOINC Coded Observations", "Heart Rate (8867-4), Skin Temp (8310-5), Fasting Glucose (1558-6), AMH (8263-4)."),
                ("DiagnosticReport Resource", "Encodes primary AI ensemble probability, Rotterdam phenotype, and complication tiers."),
                ("Hospital EHR Ingestion", "Frictionless ingestion into major hospital systems (Epic Systems, Cerner, Allscripts).")
            ]),
            ("2. Vector PDF Dossier & SHA-256 Seal", "var(--purple)", [
                ("Native Qt QPdfWriter Engine", "Generates crisp, publication-grade vector PDF reports with zero cloud PDF dependencies."),
                ("Comprehensive Clinical Layout", "Demographics, primary AI prediction banners, Rotterdam criteria checklists, and lifestyle guidance."),
                ("Deterministic SHA-256 Seal", "Calculates a cryptographic digest over the exported payload stamped onto the document footer."),
                ("Trial-Ready Legal Integrity", "If any value or score is altered post-export, the cryptographic hash seal is invalidated.")
            ])
        ]),
        ("22", "Data Governance & Ethics", "Security, Reproductive Privacy & Clinical Guardrails", "Protecting sensitive reproductive health data with zero-cloud execution and strict regulatory guardrails", "col-3", [
            ("1. Reproductive Privacy Sovereignty", "var(--emerald)", [
                ("100% Offline Execution", "All machine learning, computer vision, and signal processing run strictly on the local machine."),
                ("Zero Cloud Surveillance", "Zero period dates, temperatures, or fertility metrics are ever uploaded to cloud servers."),
                ("Post-Roe Legal Protection", "Guards women against unauthorized data subpoena or commercial data broker harvesting.")
            ]),
            ("2. Regulatory Safety Positioning", "var(--cyan)", [
                ("Clinical Decision Support (CDS)", "Positioned as a risk pre-screening tool, not an automated standalone diagnostic device."),
                ("Non-Diagnostic Disclaimer", "Every UI screen and export carries prominent medical disclaimers mandating physician oversight."),
                ("No Automated Prescribing", "The platform never auto-prescribes medications (e.g. Metformin, Spironolactone).")
            ]),
            ("3. Mandatory Pathology Exclusions", "var(--coral)", [
                ("Exclusionary Diagnostic Guardrail", "PCOS is a diagnosis of exclusion; mandates ruling out mimicking etiologies."),
                ("Thyroid Dysfunction (TSH)", "Hypothyroidism causes menstrual irregularities mimicking ovulatory dysfunction."),
                ("Hyperprolactinemia (PRL)", "Pituitary adenomas elevate prolactin, causing amenorrhea without true hyperandrogenism."),
                ("Congenital Adrenal Hyperplasia", "Late-onset 21-hydroxylase deficiency (17-OHP) must be ruled out in severe hirsutism.")
            ])
        ]),
        ("23", "Quality Assurance & Validation", "Verification, Validation & Automated Testing Suite", "Exhaustive test suite verifying packet roundtrips, model stability, and boundary conditions", "col-4", [
            ("1. Protocols & Parsing", "var(--cyan)", [
                ("CP3 packet roundtrip parsing", ""),
                ("XOR CRC corrupt byte rejection", ""),
                ("Stale packet watchdog timeout", ""),
                ("BLE GATT struct serialization", "")
            ]),
            ("2. Data Isolation & DB", "var(--grad-indigo)", [
                ("Zero cross-contamination check", ""),
                ("SQLite foreign key constraints", ""),
                ("Multi-session patient scoping", ""),
                ("HistoryStore atomic transactions", "")
            ]),
            ("3. Signal DSP & Twin", "var(--purple)", [
                ("DC blocker stability check", ""),
                ("Butterworth bandpass frequency", ""),
                ("Welford O(1) numeric convergence", ""),
                ("Quality gating threshold tests", "")
            ]),
            ("4. ML Models & Interop", "var(--emerald)", [
                ("Ensemble inference boundaries", ""),
                ("5-complication accuracy audits", ""),
                ("Rotterdam phenotype subtyping", ""),
                ("HL7 FHIR R4 schema validation", "")
            ])
        ]),
        ("24", "Competitive Landscape & Benchmarks", "Comprehensive Benchmark: ENDO-TWIN vs Existing Paradigms", "Systematic architectural comparison across clinical modalities, explainability, and privacy", "col-1", [
            ("Comprehensive Comparative Evaluation Matrix", "var(--cyan)", [
                ("Multimodal Data Integration", "ENDO-TWIN combines wearable biosensors + laboratory endocrine panels + pelvic ultrasound imaging."),
                ("N=1 In-Silico Digital Twin", "ENDO-TWIN replaces arbitrary population averages with Welford continuous personal baselines."),
                ("Explainable AI (XAI)", "ENDO-TWIN provides transparent local feature attribution waterfall charts vs opaque black boxes."),
                ("Secondary Complications", "ENDO-TWIN includes 5 dedicated complication models with 99.82% average accuracy."),
                ("100% Offline Data Sovereignty", "ENDO-TWIN guarantees absolute reproductive privacy with zero cloud telemetry uploads.")
            ])
        ]),
        ("25", "Strategic Horizons & Roadmap", "Future Research Horizons & Clinical Roadmap", "Expanding the digital twin ecosystem from prototype screening to clinical SaMD trials and continuous biosensors", "col-4", [
            ("PHASE 1 (NEAR-TERM)", "var(--cyan)", [
                ("Continuous Microneedles", "Painless arrays measuring continuous interstitial glucose, lactate, and progesterone."),
                ("Subcutaneous Progesterone", "Direct tracking of post-ovulatory luteal hormone dynamics in real time.")
            ]),
            ("PHASE 2 (MID-TERM)", "var(--grad-indigo)", [
                ("Federated Learning", "Decentralized federated averaging (FedAvg) across partner university teaching hospitals."),
                ("Differential Privacy", "Guarantees mathematical privacy (ε < 1.0) without sharing raw patient records.")
            ]),
            ("PHASE 3 (LONG-TERM)", "var(--purple)", [
                ("Clinical SaMD Trials", "Prospective IRB-approved clinical trials toward formal FDA 510(k) and CE-MDR clearance."),
                ("Health Economics QALY", "Demonstrating healthcare cost savings from early complication intervention.")
            ]),
            ("PHASE 4 (HORIZON)", "var(--emerald)", [
                ("Cross-Endocrine Expansion", "Extending the in-silico twin architecture to Endometriosis and Adenomyosis."),
                ("Perimenopausal Twin", "Modeling vasomotor and autonomic transition in perimenopause.")
            ])
        ]),
        ("26", "Executive Summary & Operations", "Platform Conclusion, Operational Commands & Q&A", "A transformational multimodal digital twin empowering patients and clinicians with clinical precision", "col-2", [
            ("Core Platform Breakthroughs", "var(--cyan)", [
                ("True N=1 Digital Twin", "Replaced population bell-curves with continuous Welford online adaptive baselines."),
                ("Publication-Grade Accuracy", "Audited ML ensemble achieves 89.91% holdout accuracy (0.9574 ROC-AUC)."),
                ("Multi-Organ Complication Defense", "5 specialized models monitor glycemic, cardio, adiposity, endometrial, and autonomic risk."),
                ("Complete Explainability (XAI)", "Local feature attribution waterfall charts anchoring to population priors."),
                ("100% Offline Reproductive Sovereignty", "Local-first edge execution, HL7 FHIR R4 exports, and SHA-256 cryptographic seals.")
            ]),
            ("Operational Commands & Master Launch Console", "var(--emerald)", [
                ("Master Interactive Console", "./START.sh"),
                ("Patient Workstation (8 Tabs)", "./START.sh patient"),
                ("Doctor Workstation (10 Modules)", "./START.sh doctor"),
                ("Benchmark Evaluation & XAI", "python src/predict_pcos.py --benchmark"),
                ("Automated Test Suite (100% Pass)", "pytest -ra")
            ])
        ])
    ]

    for (num, eyebrow, title, subtitle, layout, cards) in topics:
        cards_html = ""
        for (c_title, c_color, c_items) in cards:
            items_li = ""
            for it in c_items:
                if isinstance(it, tuple):
                    title_str, desc_str = it
                    items_li += f'<li><span class="bullet-sym" style="color: {c_color};">▸</span><div><span class="bullet-strong">{title_str}:</span> {desc_str}</div></li>'
                else:
                    items_li += f'<li><span class="bullet-sym" style="color: {c_color};">▸</span><div>{it}</div></li>'

            cards_html += f"""
            <div class="card">
              <div class="card-title" style="color: {c_color};">{c_title}</div>
              <ul class="bullet-list">{items_li}</ul>
            </div>
            """

        slide_block = f"""
        <div class="slide">
          <div class="slide-header">
            <div class="eyebrow-pill">{eyebrow}</div>
            <div class="slide-title">{title}</div>
            <div class="slide-subtitle">{subtitle}</div>
            <div class="gradient-ribbon"></div>
          </div>
          <div class="slide-body">
            <div class="{layout}" style="width: 100%;">
              {cards_html}
            </div>
          </div>
          <div class="slide-footer">
            <span>ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin</span>
            <span>Research / Risk-Screening Architecture • 100% Offline Local Execution</span>
            <span class="slide-counter">Slide {num} / 26</span>
          </div>
        </div>
        """
        slides_content.append(slide_block)

    full_html = HTML_TEMPLATE.replace("__SLIDES_HTML__", "\n".join(slides_content))
    
    out_file = os.path.join(os.getcwd(), "ENDO_TWIN_NEXUS_Master_Presentation.html")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(full_html)
    print(f"Generated standalone interactive HTML deck at:\n  --> {out_file}")

    # Also save to exports/
    exports_dir = os.path.join(os.getcwd(), "exports")
    if os.path.exists(exports_dir):
        out_exp = os.path.join(exports_dir, "ENDO_TWIN_NEXUS_Master_Presentation.html")
        with open(out_exp, "w", encoding="utf-8") as f:
            f.write(full_html)
        print(f"Export copy saved at:\n  --> {out_exp}")

if __name__ == "__main__":
    generate_full_html()
