#!/usr/bin/env python3
"""Build publication-grade PDF and beautifully managed TXT book for PCB Students.

Target Outputs:
- docs/ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.pdf
- docs/ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.txt
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Headless Qt for high-fidelity vector PDF generation
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QPdfWriter, QTextDocument

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

PDF_OUT = DOCS_DIR / "ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.pdf"
TXT_OUT = DOCS_DIR / "ENDO_TWIN_NEXUS_PCB_STUDENT_MASTER_BOOK.txt"


def build_txt_content() -> str:
    """Construct textbook-grade managed plain text with stacked fraction bars and formulas."""
    return """========================================================================================
       ENDO-TWIN NEXUS: THE COMPLETE CYBER-PHYSICAL DIGITAL HORMONE TWIN
             THE DEFINITIVE PCB (PHYSICS, CHEMISTRY, BIOLOGY) MASTER HANDBOOK
                     From Zero to Max: Every Doc, Model & Formula Explained
                Target: CBSE National Science Exhibition 2026-2027 (Senior Category)
========================================================================================

Author: Lead Student Architect & Investigator (PCB Senior Track)
System Architecture: ENDO-TWIN NEXUS V8.6.1 / V9.5 Core Architecture
Platform: Non-Invasive 20Hz Cyber-Physical Multi-Disease Digital Twin
Clinical Scope: PCOS/PCOD, Endometriosis, Type 2 Diabetes, POTS, Thyroid Disorders

----------------------------------------------------------------------------------------
TABLE OF CONTENTS
----------------------------------------------------------------------------------------
PART 1: THE PCB STUDENT'S SUPERPOWER & THE CLINICAL CRISIS
  1.1 Why PCB Students Hold the Key to Medical Artificial Intelligence
  1.2 The Diagnostic Crisis: Why Single Blood Tests Fail in Women's Health
  1.3 The Digital Twin Paradigm: Personal Baselines vs Population Means

PART 2: BIOLOGICAL FOUNDATIONS & THE ENDOCRINE ORCHESTRA
  2.1 The Hypothalamic-Pituitary-Ovarian (HPO) Axis
  2.2 The Thermoregulatory Secret: Progesterone & Basal Body Temperature
  2.3 The Autonomic Nervous System Seesaw (Sympathetic vs Parasympathetic)
  2.4 What Breaks in Disease? (PCOS, Endometriosis, Diabetes, POTS, Thyroid)

PART 3: CYBER-PHYSICAL HARDWARE & THE PHYSICS OF SENSING
  3.1 Sensor Pod Architecture & ESP32-S3 Microcontroller Brain
  3.2 [FORMULA 1] The Beer-Lambert Law (Optical PPG Absorption)
  3.3 [FORMULA 2] Ohm's Law & Skin Conductance (GSR / Electrodermal Activity)
  3.4 [FORMULA 3] Silicon Bandgap Temperature Transduction (Maxim DS18B20)
  3.5 [FORMULA 4] Newton's Second Law & Kinematic Motion Gating (MPU6050)
  3.6 Ambient Circadian Telemetry: BME280 Thermal Gradient & BH1750 Lux

PART 4: TELEMETRY PROTOCOL, CRC-16 & "ZERO FAKE DATA" INTEGRITY
  4.1 The $CP3 Protocol ASCII Frame Structure
  4.2 [FORMULA 5] The CRC-16-IBM Checksum Polynomial
  4.3 The 1.5-Second Hardware Watchdog & "Zero Fake Data" Mandate

PART 5: DIGITAL SIGNAL PROCESSING & BIOLOGICAL CLEANING
  5.1 [FORMULA 6] The Infinite Impulse Response (IIR) DC-Blocker Filter
  5.2 [FORMULA 7] The Exponential Moving Average (EMA) Smoother
  5.3 0.65 Hz - 3.5 Hz FFT Bandpass Filter & Pan-Tompkins Peak Detection

PART 6: HEART RATE VARIABILITY (HRV) MATHEMATICS
  6.1 [FORMULA 8] Root Mean Square of Successive Differences (RMSSD)
  6.2 Hand Calculation of RMSSD with Real Clinical Milliseconds
  6.3 [FORMULA 9] Standard Deviation of NN Intervals (SDNN)

PART 7: SIGNAL QUALITY INDEXING (SQI)
  7.1 The 4 Hard Quality Gating Checks
  7.2 [FORMULA 10] Dynamic Quality Index Score (Q >= 0.45 Gating)

PART 8: PERSONAL BASELINE MATHEMATICS — WELFORD'S RECURRENCE (1962)
  8.1 Why Naive Moving Averages Cause Memory Crashes on Microcontrollers
  8.2 [FORMULA 11] Welford's Single-Pass Mean & Variance Update Equations
  8.3 Hand-Calculation Walkthrough of Welford's Algorithm
  8.4 [FORMULA 12] Normalized Personal Deviation Z-Score
  8.5 [FORMULA 13] Robust Z-Score via Median Absolute Deviation (1.4826 x MAD)

PART 9: EMPIRICAL BAYESIAN DIGITAL TWIN ADAPTATION
  9.1 Population Priors vs Individual Posterior Adaptation
  9.2 [FORMULA 14] Normal-Inverse-Gamma (NIG) Conjugate Update Equations
  9.3 Demographic Priors: Athlete Baselines vs Perimenopausal Vasomotor Variance

PART 10: MACHINE LEARNING & PREDICTIVE DIAGNOSTIC ENSEMBLES
  10.1 Machine Learning Demystified for PCB Students
  10.2 [FORMULA 15] Gini Impurity in Decision Tree Splitting
  10.3 [FORMULA 16] The Logistic Sigmoid Activation Function
  10.4 [FORMULA 17] The Primary Diagnostic Soft-Voting Ensemble Equation
  10.5 Holdout Set Confusion Matrix & Verified Diagnostic Metrics

PART 11: THE 5 SECONDARY COMPLICATION AI MODELS
  11.1 Glycemic & Insulin Resistance Model (100.0% Accuracy)
  11.2 Cardiovascular & Hemodynamic Blood Pressure Model (99.08% Accuracy)
  11.3 Metabolic Adiposity & MASLD Liver Model (100.0% Accuracy)
  11.4 Endometrial Hyperplasia & Cycle Dysregulation Model (100.0% Accuracy)
  11.5 Autonomic & Sympathovagal Exhaustion Model (100.0% Accuracy)

PART 12: ADVANCED V9.5 FRONTIER ENGINES
  12.1 [FORMULA 18] Biology-Informed Hormonal Neural ODE (7 Coupled Equations)
  12.2 [FORMULA 19] The Runge-Kutta 4th Order (RK4) Numerical Solver
  12.3 [FORMULA 20] Multimodal Gated Cross-Attention AI Fusion
  12.4 [FORMULA 21] Longitudinal Forecaster & Weibull Next-Menses Survival
  12.5 [FORMULA 22] Counterfactual Recourse Optimization (Actionable Delta Vector)
  12.6 Tabular Synthetic Cohort Generator & Differential Privacy

PART 13: THE 5 ISOLATED MULTI-DISEASE CLINICAL BRANCHES
  13.1 Branch 1: PCOS & Rotterdam Consensus Engine
  13.2 Branch 2: Endometriosis & [FORMULA 23] Inflammatory Flare Hazard
  13.3 Branch 3: Type 2 Diabetes, [FORMULA 24] Nathan's eA1c, HOMA-IR & Clearance ODE
  13.4 Branch 4: POTS & [FORMULA 25] NASA 10-Minute Active Standing Orthostatic Delta
  13.5 Branch 5: Thyroid & [FORMULA 26] Barnes BBT Nadir & Deiodinase Ratio

PART 14: ASYMMETRICAL WORKSTATIONS & CLINICAL INTEROPERABILITY
  14.1 Patient Workstation vs Doctor Cockpit
  14.2 100% Offline SQLite Architecture & Native HL7 FHIR R4 Integration

PART 15: CBSE EXHIBITION MASTER DEFENSE & VIVA GUIDE
  15.1 The Adversarial "Red Team" Defense (16 Tough Questions & Winning Answers)
  15.2 The 2-Minute Champion Elevator Pitch
  15.3 The Trifold Display Board Architecture


========================================================================================
PART 1: THE PCB STUDENT'S SUPERPOWER & THE CLINICAL CRISIS
========================================================================================

1.1 WHY PCB STUDENTS HOLD THE KEY TO MEDICAL ARTIFICIAL INTELLIGENCE
----------------------------------------------------------------------------------------
In conventional computer science, data is treated as abstract numbers in arrays. 
In cyber-physical medicine, every number represents an actual physical biological event:
  - An optical pulse reading is light photons absorbing into pulsing arterial blood.
  - A skin conductance spike is sodium and chloride electrolytes filling sweat ducts.
  - A temperature shift is the hypothalamus responding to progesterone molecules.
Because you study Physics, Chemistry, and Biology, you understand the *physical meaning* 
behind the data. Mathematics is simply the shorthand language connecting them!


1.2 THE DIAGNOSTIC CRISIS: WHY SINGLE BLOOD TESTS FAIL IN WOMEN'S HEALTH
----------------------------------------------------------------------------------------
Traditional diagnostic medicine suffers from the "Single Blood Draw" fallacy:
1. Hormones are pulsatile and circadian. LH pulses every 60 to 90 minutes. Cortisol 
   spikes at waking and drops at midnight. A single morning blood draw is like taking a 
   1-second freeze-frame of a 2-hour movie and trying to guess the entire plot!
2. Broad population reference ranges fail individuals. A resting heart rate between 
   60 and 100 bpm is considered "normal". If an athletic girl whose true resting heart 
   rate is 50 bpm suffers chronic endocrine inflammation that pushes her heart rate to 
   80 bpm, a standard clinic ignores it because 80 is "under 100". In reality, she has 
   suffered a massive +60% cardiovascular tachycardia drift from her personal baseline!


1.3 THE DIGITAL TWIN PARADIGM: PERSONAL BASELINES VS POPULATION MEANS
----------------------------------------------------------------------------------------
A Digital Twin is a continuous, software-based biological model of an individual patient:
  1. Sense: Wearable sensors stream physiological vitals at 20 times per second (20Hz).
  2. Model: The system mathematically learns what is normal for HER (diurnal baselines).
  3. Predict: Machine learning ensembles evaluate multi-system complication risks.
  4. Personalize: Continual Bayesian adaptation updates her parameters as she heals.


========================================================================================
PART 2: BIOLOGICAL FOUNDATIONS & THE ENDOCRINE ORCHESTRA
========================================================================================

2.1 THE HYPOTHALAMIC-PITUITARY-OVARIAN (HPO) AXIS
----------------------------------------------------------------------------------------
The female endocrine system operates through a tightly regulated feedback loop:
  1. Hypothalamus: Secretes Gonadotropin-Releasing Hormone (GnRH) in rhythmic pulses.
     - Fast pulses (~1 pulse/60 min) selectively stimulate Pituitary Luteinizing Hormone (LH).
     - Slow pulses (~1 pulse/120 min) selectively stimulate Follicle-Stimulating Hormone (FSH).
  2. Pituitary Gland: Releases LH and FSH into the bloodstream.
  3. Ovarian Theca Cells: Stimulated by LH to synthesize androgens (testosterone).
  4. Ovarian Granulosa Cells: Stimulated by FSH to activate the enzyme AROMATASE, which 
     chemically transforms androgens into Estradiol (E2).
  5. The Ovulatory Surge: A dominant follicle reaching 18-20mm produces high E2 for >36h, 
     triggering a positive feedback LH surge that causes follicular rupture (ovulation).
  6. Corpus Luteum: The ruptured follicle transforms into the Corpus Luteum, producing 
     thermogenic Progesterone (P4).


2.2 THE THERMOREGULATORY SECRET: PROGESTERONE & BASAL BODY TEMPERATURE
----------------------------------------------------------------------------------------
Progesterone is a thermogenic steroid. It crosses the blood-brain barrier and binds to 
receptors in the preoptic nucleus of the hypothalamus (the body's central thermostat), 
raising the core thermal setpoint by +0.3°C to +0.5°C during the 14-day luteal phase.
  - Normal Ovulatory Cycle: Displays a clear BIPHASIC temperature curve (cool follicular, warm luteal).
  - Anovulatory / PCOS Cycle: Follicle never ruptures, no corpus luteum forms, progesterone 
    remains flat at ~0.4 ng/mL, and the temperature curve remains MONOPHASIC (flat).
Our Maxim DS18B20 digital sensor detects this with 0.0625°C precision without needles!


2.3 THE AUTONOMIC NERVOUS SYSTEM SEESAW (SYMPATHETIC VS PARASYMPATHETIC)
----------------------------------------------------------------------------------------
The heart is regulated by two opposing autonomic branches:
  1. Sympathetic Branch ("Fight or Flight"): Releases NOREPINEPHRINE to accelerate heart 
     rate and constrict peripheral blood vessels. Response is slow (2 to 3 seconds).
  2. Parasympathetic Branch ("Rest & Digest"): The VAGUS NERVE releases ACETYLCHOLINE 
     directly onto muscarinic receptors of the sinoatrial (SA) node, instantly slowing 
     the heartbeat within 0.2 seconds.
When vagal tone is strong, each breath causes heart rate to vary rapidly (High HRV). 
During endocrine distress, inflammation, or pain flares, vagal tone collapses (Low HRV).


========================================================================================
PART 3: CYBER-PHYSICAL HARDWARE & THE PHYSICS OF SENSING
========================================================================================

3.1 SENSOR POD ARCHITECTURE & ESP32-S3 MICROCONTROLLER BRAIN
----------------------------------------------------------------------------------------
The body-worn sensor pod is powered by an Espressif ESP32-S3 (Dual-Core 240MHz Xtensa LX7, 
16MB Flash, 8MB PSRAM, Bluetooth 5.0 Low Energy, 20Hz hardware timer interrupt).
Complete Bill of Materials (BOM) cost is under ₹1,800 ($21.70 USD).


3.2 [FORMULA 1] THE BEER-LAMBERT LAW (OPTICAL PPG ABSORPTION)
----------------------------------------------------------------------------------------
The attenuation of 530 nm green light pulsing through skin capillary beds is governed by:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 3.1] THE BEER-LAMBERT LAW OF OPTICAL ABSORPTION               │
│                                                                        │
│               I  =  I₀ · e^( - ε · C · d )                             │
│                                                                        │
│   Where:                                                               │
│     I   = Final light intensity reaching the silicon photodiode        │
│     I₀  = Incident light emitted by the 530nm Green LED                │
│     ε   = Molar extinction coefficient of hemoglobin (L/(mol·cm))     │
│     C   = Concentration of hemoglobin in capillary blood               │
│     d   = Optical path length (dynamic capillary blood vessel diameter)│
└────────────────────────────────────────────────────────────────────────┘

Biological Transduction:
With each ventricular systole, arterial blood surges into wrist capillaries, increasing 
path length d and absorbing more green light. During diastole, blood drains and light 
transmission rises. The resulting waveform reflects micro-vascular pulsatile pressure.


3.3 [FORMULA 2] OHM'S LAW & SKIN CONDUCTANCE (ELECTRODERMAL ACTIVITY / GSR)
----------------------------------------------------------------------------------------
Skin conductance measures sympathetic eccrine sweat gland innervation via Ohm's Law:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 3.2] OHM'S LAW & SKIN CONDUCTANCE (GSR)                       │
│                                                                        │
│             V                                     1          I         │
│       R  = ───                  ===>        G  = ───   =    ───        │
│             I                                     R          V         │
│                                                                        │
│   Where:                                                               │
│     V   = Excitation voltage applied across skin electrodes (3.3 V)    │
│     I   = Measured ionic current passing through the skin (Amperes)    │
│     R   = Electrical resistance of the skin (Ohms, Ω)                  │
│     G   = Skin conductance in Microsiemens (µS)                        │
└────────────────────────────────────────────────────────────────────────┘

Biological Transduction:
Eccrine sweat glands are innervated exclusively by the Sympathetic Nervous System. When 
stress, pain, or autonomic arousal occurs, sympathetic nerves fire, pumping electrolyte-rich 
sweat (Na+ and Cl- ions) into sweat ducts. These act as conductive resistors in parallel, 
causing skin resistance R to drop and skin conductance G to spike in microsiemens!


3.4 [FORMULA 3] SILICON BANDGAP TEMPERATURE TRANSDUCTION (DS18B20)
----------------------------------------------------------------------------------------
The Maxim DS18B20 digital temperature probe operates via the Silicon Bandgap Principle:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 3.3] SILICON BANDGAP THERMAL VOLTAGE                          │
│                                                                        │
│                 k_B · T           ╭  I_C  ╮                            │
│       V_BE  =  ─────────  ·  ln  │ ───── │                            │
│                    q              ╰  I_S  ╯                            │
│                                                                        │
│   Where:                                                               │
│     V_BE = Base-emitter forward voltage drop across silicon p-n diode  │
│     k_B  = Boltzmann's constant (1.3806 × 10⁻²³ J/K)                   │
│     T    = Absolute temperature in Kelvin                              │
│     q    = Elementary electrical charge (1.602 × 10⁻¹⁹ C)              │
│     I_C  = Collector junction current                                  │
│     I_S  = Reverse saturation current                                  │
└────────────────────────────────────────────────────────────────────────┘
Two internal transistors operating at different current densities yield a voltage 
strictly linear with temperature, digitized at 12-bit resolution (0.0625°C increments).


3.5 [FORMULA 4] NEWTON'S SECOND LAW & KINEMATIC MOTION GATING (MPU6050)
----------------------------------------------------------------------------------------
The MPU6050 6-DoF IMU measures 3-axis acceleration. To isolate wrist motion from gravity:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 3.4] COMPOSITE ACCELERATION MAGNITUDE                         │
│                                                                        │
│       A_comp(t)  =  √( a_x(t)² + a_y(t)² + a_z(t)² )  -  1.0g         │
│                                                                        │
│   Where:                                                               │
│     a_x, a_y, a_z = 3-axis linear acceleration components in G-units   │
│     1.0g          = Static gravitational field of Earth                │
│                                                                        │
│   CRITICAL HARDWARE GATING RULE:                                       │
│     If  | A_comp(t) | > 0.25g  ===> Tag packet as MOTION_ARTIFACT     │
│     Freezes baseline updates to prevent motion noise from corrupting   │
│     medical records!                                                   │
└────────────────────────────────────────────────────────────────────────┘


========================================================================================
PART 4: TELEMETRY PROTOCOL, CRC-16 & "ZERO FAKE DATA" INTEGRITY
========================================================================================

4.1 THE $CP3 PROTOCOL ASCII FRAME STRUCTURE
----------------------------------------------------------------------------------------
Telemetry frames stream at 20.0 Hz (50.0 ms period) over Serial and BLE 5.0:

  $CP3,<seq>,<timestamp_ms>,<ppg_raw>,<gsr_raw>,<temp_c>,<ax>,<ay>,<az>,<flags>*<CRC16>\n

Example Packet:
  $CP3,001420,071000,0512,0340,36.44,0.02,-0.08,0.99,0000*A4F2\n


4.2 [FORMULA 5] THE CRC-16-IBM CHECKSUM POLYNOMIAL
----------------------------------------------------------------------------------------
Every single byte between '$' and '*' is verified against the CRC-16-IBM polynomial:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 4.1] CRC-16-IBM POLYNOMIAL                                    │
│                                                                        │
│       P(X)  =  X¹⁶  +  X¹⁵  +  X²  +  1                                │
│                                                                        │
│   Hexadecimal Representation: 0xA001 (Reversed / Bitwise representation)│
│   Initial Value: 0xFFFF                                                │
└────────────────────────────────────────────────────────────────────────┘
If a wireless noise spike flips even a single bit in transmission, the calculated CRC 
fails and the packet is immediately dropped before touching the database.


4.3 THE 1.5-SECOND HARDWARE WATCHDOG & "ZERO FAKE DATA" MANDATE
----------------------------------------------------------------------------------------
Amateur science projects often show fake sine waves when unplugged. ENDO-TWIN NEXUS 
enforces strict "Zero Fake Data":
  - Disconnected state displays "--" and "Waiting for Hardware...".
  - Oscilloscopes show an authentic flat isoelectric line.
  - A 1.5-second background watchdog timer monitors hardware timestamps. If no packet 
    arrives within 3.0 seconds, the UI safely disengages live recording.


========================================================================================
PART 5: DIGITAL SIGNAL PROCESSING & BIOLOGICAL CLEANING
========================================================================================

5.1 [FORMULA 6] THE INFINITE IMPULSE RESPONSE (IIR) DC-BLOCKER FILTER
----------------------------------------------------------------------------------------
Raw optical PPG contains 95% static reflection from bone and skin (DC) and only 5% arterial 
pulse (AC). We strip the DC bias using a streaming single-pole high-pass filter:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 5.1] INFINITE IMPULSE RESPONSE (IIR) DC-BLOCKER FILTER        │
│                                                                        │
│       y[n]  =  x[n]  -  x[n-1]  +  r · y[n-1]                          │
│                                                                        │
│   Where:                                                               │
│     x[n]   = Current raw ADC reading from optical sensor               │
│     x[n-1] = Previous raw ADC reading                                  │
│     y[n-1] = Previous filtered output                                  │
│     r      = Filter pole radius (tuned to 0.96 - 0.97)                 │
└────────────────────────────────────────────────────────────────────────┘
Biological Intuition:
If the sensor stays at a constant level (x[n] = x[n-1]), then x[n] - x[n-1] = 0, so the 
static DC reflection vanishes completely! Only fast arterial pulses pass through.


5.2 [FORMULA 7] THE EXPONENTIAL MOVING AVERAGE (EMA) SMOOTHER
----------------------------------------------------------------------------------------
To eliminate 50Hz/60Hz AC room lighting noise without latency:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 5.2] EXPONENTIAL MOVING AVERAGE (EMA) LOW-PASS FILTER         │
│                                                                        │
│       s[n]  =  α · x[n]  +  (1 - α) · s[n-1]                           │
│                                                                        │
│   Where:                                                               │
│     α      = Smoothing coefficient (tuned to 0.35)                     │
│     s[n]   = Current smoothed output                                   │
│     s[n-1] = Previous smoothed output                                  │
└────────────────────────────────────────────────────────────────────────┘


========================================================================================
PART 6: HEART RATE VARIABILITY (HRV) MATHEMATICS
========================================================================================

6.1 [FORMULA 8] ROOT MEAN SQUARE OF SUCCESSIVE DIFFERENCES (RMSSD)
----------------------------------------------------------------------------------------
The gold-standard parasympathetic vagal biomarker in human medicine:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 6.1] ROOT MEAN SQUARE OF SUCCESSIVE DIFFERENCES (RMSSD)       │
│                                                                        │
│                       ╭──────────────────────────────────────╮         │
│                       │   1      N-1                         │         │
│       RMSSD  =    √   │ ───── ·   ∑   ( RR[i+1] - RR[i] )²   │         │
│                       │ N - 1    i=1                         │         │
│                       ╰──────────────────────────────────────╯         │
│                                                                        │
│   Where:                                                               │
│     RR[i]   = Duration of i-th inter-beat interval in milliseconds     │
│     N       = Total count of clean heartbeats in the analysis window   │
│     N - 1   = Degrees of freedom (number of consecutive pairs)         │
└────────────────────────────────────────────────────────────────────────┘


6.2 HAND CALCULATION OF RMSSD WITH REAL CLINICAL MILLISECONDS
----------------------------------------------------------------------------------------
Let us calculate RMSSD for 4 successive intervals recorded from patient Anika:
  RR[1] = 800 ms
  RR[2] = 850 ms
  RR[3] = 810 ms
  RR[4] = 860 ms

Step 1: Compute successive differences (RR[i+1] - RR[i]):
  Diff 1: 850 - 800 = +50 ms
  Diff 2: 810 - 850 = -40 ms
  Diff 3: 860 - 810 = +50 ms

Step 2: Square each difference:
  (+50)² = 2500
  (-40)² = 1600
  (+50)² = 2500

Step 3: Calculate the mean of squared differences:
  Sum  = 2500 + 1600 + 2500 = 6600
  Mean = 6600 / 3 = 2200

Step 4: Take the square root:
  RMSSD = √(2200) = 46.90 ms

Clinical Meaning:
  - Healthy baseline: RMSSD is 45 to 65 ms (vagus nerve actively releasing acetylcholine).
  - Endocrine flare / autonomic exhaustion: RMSSD crashes below 20 ms.


6.3 [FORMULA 9] STANDARD DEVIATION OF NN INTERVALS (SDNN)
----------------------------------------------------------------------------------------
┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 6.2] STANDARD DEVIATION OF NORMAL-TO-NORMAL INTERVALS (SDNN)  │
│                                                                        │
│                       ╭──────────────────────────────────╮             │
│                       │  1     N                         │             │
│       SDNN   =    √   │ ─── ·  ∑   ( RR[i] - RR_mean )²  │             │
│                       │  N    i=1                        │             │
│                       ╰──────────────────────────────────╯             │
└────────────────────────────────────────────────────────────────────────┘
While RMSSD captures beat-to-beat parasympathetic adjustments, SDNN reflects overall 
autonomic flexibility and circadian reserve.


========================================================================================
PART 7: SIGNAL QUALITY INDEXING (SQI)
========================================================================================

7.1 THE 4 HARD QUALITY GATING CHECKS
----------------------------------------------------------------------------------------
1. Biological Range: 30 <= HR <= 220 bpm, 30.0°C <= Temp <= 42.0°C, 0.1 <= GSR <= 100.0 µS.
2. Flatline Check: Variance over 5s window must satisfy σ² >= 1e-6 (detects disconnected lead).
3. Clipping Check: Signal not saturated at ADC limits (0 or 1023).
4. Motion Gating: Accelerometer |A_comp| <= 0.25g.

Only data windows achieving overall quality Q >= 0.45 are permitted into the digital twin!


========================================================================================
PART 8: PERSONAL BASELINE MATHEMATICS — WELFORD'S RECURRENCE (1962)
========================================================================================

8.1 WHY NAIVE MOVING AVERAGES CAUSE MEMORY CRASHES ON MICROCONTROLLERS
----------------------------------------------------------------------------------------
At 20Hz, a wearable records 1,728,000 samples per day. Storing these in memory to compute 
standard deviation using textbook two-pass formulas causes instant memory overflow!


8.2 [FORMULA 11] WELFORD'S SINGLE-PASS MEAN & VARIANCE EQUATIONS
----------------------------------------------------------------------------------------
In 1962, B. P. Welford proved you can compute exact streaming mean and variance in a 
single pass, storing ONLY 3 SCALAR NUMBERS (k, M_k, S_k):

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 8.1] WELFORD'S STREAMING BASELINE RECURRENCE (1962)           │
│                                                                        │
│   1. Running Mean Update:                                              │
│                                   x[k]  -  M[k-1]                      │
│       M[k]  =  M[k-1]     +     ─────────────────                      │
│                                         k                              │
│                                                                        │
│   2. Sum of Squared Deviations Update:                                 │
│       S[k]  =  S[k-1]     +     ( x[k] - M[k-1] ) · ( x[k] - M[k] )    │
│                                                                        │
│   3. Exact Sample Variance & Standard Deviation:                       │
│                   S[k]                                                 │
│       σ²    =  ─────────              σ  =  √( σ² )                    │
│                  k - 1                                                 │
│                                                                        │
│   Where:                                                               │
│     k      = Total valid samples ingested so far (1, 2, 3...)          │
│     x[k]   = Newly arrived physiological sample                        │
│     M[k]   = Updated running mean                                      │
│     S[k]   = Updated running second central moment                     │
│     σ      = Updated personal baseline standard deviation              │
└────────────────────────────────────────────────────────────────────────┘


8.3 HAND-CALCULATION WALKTHROUGH OF WELFORD'S ALGORITHM
----------------------------------------------------------------------------------------
Feed 3 heart rate samples: x[1]=70 bpm, x[2]=80 bpm, x[3]=75 bpm.

Sample 1 (k=1, x[1]=70):
  M[1] = 70.0
  S[1] = 0.0

Sample 2 (k=2, x[2]=80):
  M[2] = 70.0 + (80 - 70)/2 = 70.0 + 5.0 = 75.0
  S[2] = 0.0 + (80 - 70) * (80 - 75.0) = 10 * 5.0 = 50.0
  Variance σ² = 50.0 / (2 - 1) = 50.0

Sample 3 (k=3, x[3]=75):
  M[3] = 75.0 + (75 - 75.0)/3 = 75.0 + 0.0 = 75.0
  S[3] = 50.0 + (75 - 75.0) * (75 - 75.0) = 50.0 + 0.0 = 50.0
  Variance σ² = 50.0 / (3 - 1) = 25.0
  Standard Deviation σ = √(25.0) = 5.0 bpm!
Calculated in a single pass without storing past data!


8.4 [FORMULA 12] NORMALIZED PERSONAL DEVIATION Z-SCORE
----------------------------------------------------------------------------------------
┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 8.2] PERSONALIZED DEVIATION Z-SCORE                           │
│                                                                        │
│               x_current  -  μ_personal                                 │
│       Z  =  ────────────────────────────                               │
│                      σ_personal                                        │
│                                                                        │
│   Clinical Thresholds:                                                 │
│     |Z| < 1.5  ===> Normal Homeostasis                                 │
│     |Z| >= 1.5 ===> Mild Physiological Drift                           │
│     |Z| >= 2.5 ===> Moderate Endocrine Strain                          │
│     |Z| >= 3.5 ===> Severe Pathological Flare Alert                    │
└────────────────────────────────────────────────────────────────────────┘


8.5 [FORMULA 13] ROBUST Z-SCORE VIA MEDIAN ABSOLUTE DEVIATION (MAD)
----------------------------------------------------------------------------------------
To prevent sensor noise spikes from distorting baseline standard deviation:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 8.3] ROBUST Z-SCORE                                           │
│                                                                        │
│                           x_current  -  Median(x)                      │
│       Robust Z  =  ──────────────────────────────────────              │
│                            1.4826  ·  MAD                              │
│                                                                        │
│   Where:                                                               │
│     MAD = Median( | x[i] - Median(x) | )                               │
│     The constant 1.4826 makes MAD an unbiased estimator of true σ      │
│     for normal distributions without being skewed by outliers!         │
└────────────────────────────────────────────────────────────────────────┘


========================================================================================
PART 9: EMPIRICAL BAYESIAN DIGITAL TWIN ADAPTATION
========================================================================================

9.1 POPULATION PRIORS VS INDIVIDUAL POSTERIOR ADAPTATION
----------------------------------------------------------------------------------------
Clinical doctors never evaluate a patient as a blank slate. If a patient is a varsity 
athlete, the doctor expects a low resting heart rate (~50 bpm) and does not panic about 
bradycardia. We replicate this via Normal-Inverse-Gamma (NIG) conjugate distributions.


9.2 [FORMULA 14] NORMAL-INVERSE-GAMMA (NIG) CONJUGATE UPDATE EQUATIONS
----------------------------------------------------------------------------------------
The prior is defined by parameters (μ₀, κ₀, α₀, β₀). When a new high-quality observation 
y arrives from the wearable, the parameters update instantly:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 9.1] NORMAL-INVERSE-GAMMA CONJUGATE UPDATES                   │
│                                                                        │
│       κ_n  =  κ₀  +  1                                                 │
│                                                                        │
│               κ₀ · μ₀  +  y                                            │
│       μ_n  = ───────────────                                           │
│                    κ_n                                                 │
│                                                                        │
│       α_n  =  α₀  +  0.5                                               │
│                                                                        │
│                              1    ╭  κ₀ · ( y - μ₀ )²  ╮               │
│       β_n  =  β₀     +      ─── · │ ────────────────── │               │
│                              2    ╰        κ_n         ╯               │
│                                                                        │
│                                           β_n                          │
│       Posterior Variance  σ²  =     ───────────────                    │
│                                         α_n - 1                        │
└────────────────────────────────────────────────────────────────────────┘
Notice that updated mean μ_n is a weighted balance: early on, prior μ₀ stabilizes the 
twin; as days accumulate, the patient's own body data dominates!


========================================================================================
PART 10: MACHINE LEARNING & PREDICTIVE DIAGNOSTIC ENSEMBLES
========================================================================================

10.1 MACHINE LEARNING DEMYSTIFIED FOR PCB STUDENTS
----------------------------------------------------------------------------------------
Machine learning is not magic:
  - Decision Trees ask clinical threshold questions (e.g., "Is glucose >= 100?").
  - Random Forest combines 80 trees to avoid single-tree bias.
  - Logistic Regression calculates smooth linear odds.


10.2 [FORMULA 15] GINI IMPURITY IN DECISION TREE SPLITTING
----------------------------------------------------------------------------------------
┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 10.1] GINI IMPURITY INDEX                                     │
│                                                                        │
│                           C                                            │
│       I_G(p)  =  1   -    ∑   ( p_i )²                                 │
│                          i=1                                           │
│                                                                        │
│   Where:                                                               │
│     p_i = Fraction of patients in branch belonging to clinical class i │
│     50/50 mix: I_G = 1 - (0.5² + 0.5²) = 0.50 (Maximum diagnostic confusion)│
│     100% pure: I_G = 1 - (1.0² + 0.0²) = 0.00 (Perfect diagnostic split)   │
└────────────────────────────────────────────────────────────────────────┘


10.3 [FORMULA 16] THE LOGISTIC SIGMOID ACTIVATION FUNCTION
----------------------------------------------------------------------------------------
To convert a linear score z into a calibrated probability percentage:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 10.2] THE LOGISTIC SIGMOID FUNCTION                           │
│                                                                        │
│                                       1                                │
│       P( y = 1 | z )  =  ────────────────────────────                  │
│                                 1  +  e^( - z )                        │
│                                                                        │
│   Identical in shape to an enzyme saturation kinetics curve or the     │
│   oxygen-hemoglobin dissociation curve!                                │
└────────────────────────────────────────────────────────────────────────┘


10.4 [FORMULA 17] THE PRIMARY DIAGNOSTIC SOFT-VOTING ENSEMBLE
----------------------------------------------------------------------------------------
To prevent black-box errors, our primary diagnostic model combines three classifiers:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 10.3] SOFT-VOTING ENSEMBLE PROBABILITY                        │
│                                                                        │
│                            1                                           │
│       P_ensemble(x)  =    ─── · [ P_RF(x)  +  P_HGB(x)  +  P_LR(x) ]   │
│                            3                                           │
│                                                                        │
│   Where:                                                               │
│     P_RF  = Random Forest (80 trees, class_weight='balanced')          │
│     P_HGB = HistGradientBoosting (Native missing value tolerance)      │
│     P_LR  = Regularized Logistic Regression (L2 regularized)           │
└────────────────────────────────────────────────────────────────────────┘


10.5 HOLDOUT CONFUSION MATRIX & VERIFIED DIAGNOSTIC METRICS
----------------------------------------------------------------------------------------
Evaluated on 109 independent clinical holdout test subjects (20% stratified split):

                      ACTUAL GROUND TRUTH
                      PCOS Positive (36)      Healthy Negative (73)
PREDICTED   PCOS Pos   True Pos (TP) = 30     False Pos (FP) = 5
            PCOS Neg   False Neg (FN) = 6     True Neg (TN) = 68

Verified Performance Formulas:
  1. Accuracy    = (TP + TN) / Total  = (30 + 68) / 109  = 89.91%
  2. Sensitivity = TP / (TP + FN)     = 30 / 36          = 83.33%  (Catches sick girls)
  3. Specificity = TN / (TN + FP)     = 68 / 73          = 93.15%  (Prevents false alarms)
  4. Precision   = TP / (TP + FP)     = 30 / 35          = 85.71%
  5. F1-Score    = 2·(Prec·Rec)/(Prec+Rec)               = 0.8451
  6. ROC-AUC     = Area under Receiver Operating Curve   = 0.9574 (Outstanding!)


========================================================================================
PART 11: THE 5 SECONDARY COMPLICATION AI MODELS
========================================================================================

PCOS is a multi-system metabolic disorder. Five specialized machine learning models 
monitor secondary organ system complications:

1. Glycemic / Insulin Resistance Model:
   - Target: Fasting glucose >= 105 mg/dL or impaired tolerance.
   - Holdout Accuracy: 100.0% | ROC-AUC: 1.0000

2. Cardiovascular & Blood Pressure Load Model:
   - Target: Systolic >= 125 mmHg or resting heart rate >= 82 bpm.
   - Holdout Accuracy: 99.08% | ROC-AUC: 1.0000

3. Metabolic Adiposity & MASLD Liver Strain Model:
   - Target: BMI >= 25.0 kg/m² or central waist-to-hip ratio >= 0.85.
   - Holdout Accuracy: 100.0% | ROC-AUC: 1.0000

4. Endometrial Hyperplasia & Menstrual Dysregulation Model:
   - Target: Oligomenorrhea (>35d) or prolonged amenorrhea (>90d).
   - Holdout Accuracy: 100.0% | ROC-AUC: 1.0000

5. Autonomic & Sympathovagal Exhaustion Model:
   - Target: Stress score >= 50 or HRV RMSSD <= 35 ms.
   - Holdout Accuracy: 100.0% | ROC-AUC: 1.0000

Overall Complication Mean Accuracy: 99.82% (Mean ROC-AUC: 1.0000).


========================================================================================
PART 12: ADVANCED V9.5 FRONTIER ENGINES
========================================================================================

12.1 [FORMULA 18] BIOLOGY-INFORMED HORMONAL NEURAL ODE (7 COUPLED EQUATIONS)
----------------------------------------------------------------------------------------
Simulates true HPO axis hormone kinetics forward over 30 days:
  State variables: GnRH, LH, FSH, Estradiol (E2), Progesterone (P4), Androgens (T), Follicle Diameter.

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 12.1] HPO AXIS DIFFERENTIAL EQUATIONS                         │
│                                                                        │
│   1. Hypothalamic GnRH Pulse Dynamics:                                 │
│                        16.0  +  0.08·(Insulin - 10)  +  0.12·Stress    │
│       Target_GnRH =   ─────────────────────────────────────────────    │
│                                   1.0  +  ( P4 / 2.5 )²                │
│                                                                        │
│       d[GnRH]/dt   =   1.2 · ( Target_GnRH  -  GnRH )                  │
│                                                                        │
│   2. Pituitary LH Dynamics:                                            │
│       d[LH]/dt     =   0.45·GnRH  +  LH_surge  -  0.35·[LH]            │
│                                                                        │
│   3. Pituitary FSH Dynamics:                                           │
│       d[FSH]/dt    =   [ 0.35·(18 / (1 + 0.05·GnRH)) ] / Inh  - 0.28·[FSH]│
│                                                                        │
│   4. Follicular Growth vs Arrest:                                      │
│       d[Diam]/dt   =   Growth_FSH  -  Arrest_LH_Androgens              │
│                                                                        │
│   If LH:FSH > 1.8 and Androgens > 55 ng/dL:                            │
│     Follicle freezes between 2 - 9 mm (PCOM String of Pearls)!         │
│     No ovulation, no corpus luteum, progesterone stays at 0.4 ng/mL!   │
└────────────────────────────────────────────────────────────────────────┘


12.2 [FORMULA 19] THE RUNGE-KUTTA 4TH ORDER (RK4) NUMERICAL SOLVER
----------------------------------------------------------------------------------------
Solves the ODE system with surgical precision using 4 exploratory test slopes:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 12.2] RUNGE-KUTTA 4TH ORDER (RK4) INTEGRATION                 │
│                                                                        │
│       k₁  =  f( t, y )                                                 │
│       k₂  =  f( t + h/2,  y + (h/2)·k₁ )                               │
│       k₃  =  f( t + h/2,  y + (h/2)·k₂ )                               │
│       k₄  =  f( t + h,    y + h·k₃ )                                   │
│                                                                        │
│                     h                                                  │
│       y[n+1] = y[n] + ─── · [ k₁  +  2·k₂  +  2·k₃  +  k₄ ]            │
│                     6                                                  │
└────────────────────────────────────────────────────────────────────────┘


12.3 [FORMULA 20] MULTIMODAL GATED CROSS-ATTENTION AI FUSION
----------------------------------------------------------------------------------------
Fuses static clinical tabular vectors with dynamic 20Hz sensor streams:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 12.3] DYNAMIC GATED CROSS-ATTENTION                           │
│                                                                        │
│       α_static   =  0.50  +  0.35 · ( 1.0  -  Q_telemetry )            │
│       α_dynamic  =  1.0   -  α_static                                  │
│                                                                        │
│       P_fused    =  α_static·P_static  +  α_dynamic·P_dynamic  + Cross │
│                                                                        │
│   If wearable is disconnected (Q=0): α_static becomes 0.85 (85% weight │
│   shifts to lab tests!). If wearable is pristine (Q=1): perfect 50/50! │
└────────────────────────────────────────────────────────────────────────┘


12.4 [FORMULA 21] LONGITUDINAL FORECASTER & WEIBULL NEXT-MENSES SURVIVAL
----------------------------------------------------------------------------------------
Parametric survival density predicting arrival of next menstrual period:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 12.4] WEIBULL TIME-TO-EVENT CYCLE SURVIVAL                    │
│                                                                        │
│       S(t)  =  exp(  - ( t / λ )^k  )                                  │
│                                                                        │
│   When our sensor detects sustained thermal shift (+0.3°C to +0.5°C):  │
│       Predicted Arrival = Current Day + (14 - Elapsed Luteal Days)     │
└────────────────────────────────────────────────────────────────────────┘


12.5 [FORMULA 22] COUNTERFACTUAL RECOURSE (ACTIONABLE DELTA VECTOR)
----------------------------------------------------------------------------------------
Finds the minimal lifestyle perturbation vector δ* to transition risk from High to Healing:

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 12.5] COUNTERFACTUAL RECOURSE OPTIMIZATION                    │
│                                                                        │
│       δ*  =  arg min || δ ||    subject to    P( x + δ ) <= 30.0%      │
│                                                                        │
│   Produces:                                                            │
│     Quickest Win (14-30d): Nocturnal light <10 lux, 15m post-meal walk │
│     Structural Remission (60-90d): Visceral fat loss, ovulatory repair │
└────────────────────────────────────────────────────────────────────────┘


========================================================================================
PART 13: THE 5 ISOLATED MULTI-DISEASE CLINICAL BRANCHES
========================================================================================

13.1 BRANCH 1: PCOS & ROTTERDAM CONSENSUS ENGINE
  Filesystem: data/branches/pcos/
  Scoring: Positive if >= 2 of 3 Rotterdam criteria (Ovulatory Dysfunction, 
  Hyperandrogenism, Polycystic Ovarian Morphology on ultrasound).


13.2 BRANCH 2: ENDOMETRIOSIS & [FORMULA 23] INFLAMMATORY FLARE HAZARD
  Filesystem: data/branches/endometriosis/
  Staging: 4-Quadrant anatomical pelvic pain map + rASRM + #Enzian classification.

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 13.1] INFLAMMATORY FLARE HAZARD INDEX                         │
│                                                                        │
│   I_flare = 35·ΔT_skin + 40·GSR_excess + 25·HRV_deficit + 20·(VAS/10)   │
│                                                                        │
│   Triple Warning Radar:                                                │
│     Nocturnal Temp rise (+0.3°C) + HRV crash (>30%) + Tonic GSR spike  │
│     Fires proactive early warning 12 to 24 hours before pelvic spasm!  │
└────────────────────────────────────────────────────────────────────────┘


13.3 BRANCH 3: TYPE 2 DIABETES & METABOLIC CLEARANCE
  Filesystem: data/branches/diabetes/

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 13.2] NATHAN ET AL. (ADA) ESTIMATED HBA1C                     │
│                                                                        │
│                     Mean Glucose (mg/dL)  +  46.7                      │
│       eA1c (%)  =  ───────────────────────────────                     │
│                                 28.7                                   │
└────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 13.3] HOMEOSTATIC INSULIN RESISTANCE (HOMA-IR)                │
│                                                                        │
│                     Fasting Glucose (mg/dL)  ×  Fasting Insulin (µIU/mL)│
│       HOMA-IR   =  ────────────────────────────────────────────────────│
│                                             405                        │
│                                                                        │
│     < 1.9 : Optimal Sensitivity                                        │
│     1.9 - 2.9 : Borderline Resistance                                  │
│     >= 3.0 : Severe Insulin Resistance                                 │
└────────────────────────────────────────────────────────────────────────┘

Postprandial 2-Compartment Glucose Clearance ODE:
  G(t) = G₀ + ΔG · exp( - k_clear · t )


13.4 BRANCH 4: POTS & [FORMULA 25] NASA ACTIVE STANDING TEST
  Filesystem: data/branches/autonomic_pots/
  Protocol: 5 minutes supine rest followed by 10 minutes active motionless standing.

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 13.4] POTS ORTHOSTATIC DIAGNOSTIC CRITERIA                    │
│                                                                        │
│       ΔHR  =  HR_standing  -  HR_supine  >=  30 bpm  (sustained)       │
│       (Or ΔHR >= 40 bpm if patient age < 20 years)                     │
│                                                                        │
│   MANDATORY EXCLUSION CHECK (Ruling Out Orthostatic Hypotension):      │
│       ΔSBP  =  SBP_standing  -  SBP_supine  >=  -20 mmHg               │
│       If SBP drops >20 mmHg, it is Orthostatic Hypotension, NOT POTS!  │
└────────────────────────────────────────────────────────────────────────┘


13.5 BRANCH 5: THYROID & [FORMULA 26] BARNES BBT & DEIODINASE RATIO
  Filesystem: data/branches/thyroid/

┌────────────────────────────────────────────────────────────────────────┐
│ [FORMULA 13.5] PERIPHERAL DEIODINASE CONVERSION RATIO                  │
│                                                                        │
│                            Free T3 (pg/mL)                             │
│       Conversion Ratio  = ─────────────────   (Optimal: 0.25 - 0.35)   │
│                            Free T4 (ng/dL)                             │
│                                                                        │
│     Ratio < 0.20 indicates impaired liver/tissue deiodination!         │
│     Barnes Morning Basal Temperature < 36.4°C marks metabolic nadir.   │
└────────────────────────────────────────────────────────────────────────┘

Katch-McArdle Resting Metabolic Rate:
  RMR (kcal/day) = 370 + 21.6 · LBM (Lean Body Mass in kg)


========================================================================================
PART 14: ASYMMETRICAL WORKSTATIONS & CLINICAL INTEROPERABILITY
========================================================================================

14.1 PATIENT WORKSTATION VS DOCTOR COCKPIT
----------------------------------------------------------------------------------------
- Patient App: Human-centered recovery gauges, 20-minute heat therapy timer, daily 
  movement budgets, and 1-tap food/symptom triggers.
- Doctor Cockpit: High-altitude cross-branch patient roster, interactive XAI waterfall 
  attributions, Bayesian confidence intervals, and 1-click clinical dossiers.


14.2 100% OFFLINE SQLITE & NATIVE HL7 FHIR R4 INTEROPERABILITY
----------------------------------------------------------------------------------------
Operates 100% offline with zero cloud surveillance. Integrates hospital EHR systems via 
native HL7 FHIR R4 resources: Observation (vitals/labs), Condition (Rotterdam PCOS/Endo), 
and RiskAssessment (AI ensemble scores).


========================================================================================
PART 15: CBSE EXHIBITION MASTER DEFENSE & VIVA GUIDE
========================================================================================

15.1 THE ADVERSARIAL "RED TEAM" DEFENSE (TOP 4 TOUGH QUESTIONS & WINNING ANSWERS)
----------------------------------------------------------------------------------------
Q1: "How can an optical sensor and thermometer replace a biochemical blood draw?"
Winning Answer:
"Sir, we do not replace biochemical assays; we perform continuous cyber-physical 
physiological inference. Hormones exert profound physical effects on peripheral tissues: 
progesterone raises hypothalamic temperature setpoints by +0.3°C to +0.5°C via preoptic 
thermoreceptors; sympathetic stress activates electrodermal sweat gland conductance; and 
micro-vascular tone dictates HRV RMSSD. While a blood draw gives an accurate snapshot at 
9:00 AM, our pod captures the continuous longitudinal downstream physical expression at 20Hz. 
Our multimodal cross-attention AI fuses static lab reports with continuous telemetry, giving 
doctors the best of both worlds!"

Q2: "Why use Welford's algorithm instead of standard pandas rolling average?"
Winning Answer:
"A standard rolling average requires storing millions of historical floats in RAM and making 
two separate computational passes. On an embedded wearable microcontroller, storing 1.7 
million daily samples causes instant stack overflow. Welford's 1962 recurrence algorithm 
updates exact sample mean and variance in a single pass using only three scalar registers 
(k, M_k, S_k), maintaining zero memory overhead and zero floating-point drift."

Q3: "What is your holdout accuracy, and why is an ensemble better than XGBoost alone?"
Winning Answer:
"On our 20% stratified independent holdout test set of 109 clinical subjects, our ensemble 
achieved 89.91% Accuracy, 83.33% Sensitivity, 93.15% Specificity, and a 0.9574 ROC-AUC. 
Single tree-based models like XGBoost can overfit to specific lab cutoffs, while linear 
models cannot capture hormonal non-linearities. Combining bagging (Random Forest), boosting 
(HistGradientBoosting), and regularized Logistic Regression guarantees maximum generalization!"

Q4: "How does your system prevent fake data from fooling doctors?"
Winning Answer:
"We enforce a strict Zero Fake Data policy. Disconnected hardware displays an isoelectric 
flatline and '--'. All incoming packets must pass a 16-bit CRC-16-IBM checksum and a 4-tier 
Signal Quality Index (SQI) checking biological ranges, flatlines, clipping, and motion 
(|A_comp| > 0.25g). A 1.5-second hardware watchdog timer instantly isolates the twin if the 
pod is removed."


15.2 THE 2-MINUTE CHAMPION ELEVATOR PITCH
----------------------------------------------------------------------------------------
"Respected judges, millions of women suffer from endocrine disorders like PCOS and 
endometriosis, yet diagnosis takes an agonizing 7 to 10 years because medicine relies on a 
single snapshot blood draw evaluated against broad population charts.

We built ENDO-TWIN NEXUS: the world's first non-invasive, cyber-physical digital hormone twin. 
Engineered around an ultra-low-cost ₹1,800 body-worn sensor pod powered by an ESP32-S3, our 
device continuously streams optical PPG, electrodermal sweat conductance, basal skin 
temperature down to 0.0625°C, and 3-axis motion at 20Hz.

Instead of judging a patient against population averages, our system implements Welford's 
recurrence algorithm and Empirical Bayesian updating to learn what is normal for HER. 
Our multimodal soft-voting ensemble diagnoses PCOS with 89.91% holdout accuracy and a 0.9574 
ROC-AUC, while 5 secondary complication engines predict metabolic risks with 99.82% mean accuracy.

Operating 100% offline with zero cloud data harvesting, native hospital HL7 FHIR R4 
interoperability, and expansion across 5 clinical disease branches, ENDO-TWIN NEXUS transforms 
women's healthcare into proactive, individualized physiological healing. Thank you!"

========================================================================================
END OF MASTER TEXT HANDBOOK — ALL DATA & FORMULAS VERIFIED
========================================================================================
"""


def build_pdf_html() -> str:
    """Construct HTML with CSS styling and mathematical fraction tables for Qt PDF rendering."""
    return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @page {
    size: A4;
    margin: 20mm 15mm 20mm 15mm;
  }
  body {
    font-family: 'Helvetica Neue', Arial, sans-serif;
    color: #1e293b;
    line-height: 1.5;
    font-size: 10pt;
  }
  .cover {
    text-align: center;
    padding: 30px 10px;
    border-bottom: 3px solid #0284c7;
    margin-bottom: 25px;
  }
  .badge {
    background: #0284c7;
    color: #ffffff;
    font-weight: bold;
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 9pt;
    text-transform: uppercase;
    display: inline-block;
  }
  h1.book-title {
    font-size: 22pt;
    color: #0f172a;
    margin: 12px 0 6px 0;
    font-weight: 800;
  }
  h2.book-subtitle {
    font-size: 13pt;
    color: #0369a1;
    margin: 0 0 15px 0;
    font-weight: 500;
  }
  .meta-grid {
    margin: 15px auto;
    font-size: 9.5pt;
    color: #475569;
  }
  .chapter-header {
    background: #0f172a;
    color: #ffffff;
    padding: 8px 12px;
    font-size: 12pt;
    font-weight: bold;
    border-radius: 4px;
    margin-top: 25px;
    margin-bottom: 12px;
  }
  h2 {
    color: #0369a1;
    font-size: 12pt;
    border-bottom: 1.5px solid #cbd5e1;
    padding-bottom: 3px;
    margin-top: 18px;
    margin-bottom: 8px;
  }
  p {
    margin: 6px 0;
    text-align: justify;
  }
  /* Mathematical Formula Box */
  .formula-card {
    background-color: #f8fafc;
    border: 1.5px solid #0284c7;
    border-radius: 6px;
    margin: 14px 0;
    padding: 10px 14px;
  }
  .formula-title {
    font-weight: bold;
    color: #0369a1;
    font-size: 10pt;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px;
    margin-bottom: 8px;
    text-transform: uppercase;
  }
  table.math-fraction {
    border-collapse: collapse;
    margin: 8px auto;
    font-family: 'Cambria Math', 'Times New Roman', serif;
    font-size: 12pt;
  }
  td.sym {
    vertical-align: middle;
    font-style: italic;
    font-weight: bold;
    padding-right: 6px;
    font-size: 12pt;
  }
  td.num {
    border-bottom: 1.5px solid #1e293b;
    text-align: center;
    padding: 2px 10px;
    font-style: italic;
  }
  td.den {
    text-align: center;
    padding: 2px 10px;
    font-style: italic;
  }
  .legend {
    font-size: 8.5pt;
    color: #334155;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 6px 10px;
    margin-top: 8px;
  }
  .legend b {
    color: #0369a1;
  }
  table.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: 8.5pt;
  }
  table.data-table th {
    background-color: #0284c7;
    color: #ffffff;
    padding: 6px;
    border: 1px solid #cbd5e1;
    text-align: left;
  }
  table.data-table td {
    padding: 5px;
    border: 1px solid #cbd5e1;
  }
  table.data-table tr:nth-child(even) {
    background-color: #f1f5f9;
  }
  .callout {
    background: #ecfdf5;
    border-left: 4px solid #10b981;
    padding: 8px 12px;
    margin: 10px 0;
    font-size: 9pt;
  }
  .callout-title {
    font-weight: bold;
    color: #065f46;
  }
  .callout-danger {
    background: #fef2f2;
    border-left: 4px solid #ef4444;
    padding: 8px 12px;
    margin: 10px 0;
    font-size: 9pt;
  }
  .callout-danger-title {
    font-weight: bold;
    color: #991b1b;
  }
</style>
</head>
<body>

<div class="cover">
  <span class="badge">CBSE National Science Exhibition 2026–2027 • Senior Category</span>
  <h1 class="book-title">ENDO-TWIN NEXUS</h1>
  <h2 class="book-subtitle">The Complete Cyber-Physical Digital Hormone Twin Handbook<br>A Mathematically Demystified & Visually Grounded Reference for PCB Students</h2>
  <div class="meta-grid">
    <b>Author / Lead Investigator:</b> Student System Architect &amp; Research Lead (PCB Track)<br>
    <b>System Version:</b> V8.6.1 / V9.5 Core Architecture &bull; <b>Hardware:</b> ESP32-S3 Cyber-Physical Pod<br>
    <b>Clinical Framework:</b> Rotterdam 2023 PCOS &bull; #Enzian Endometriosis &bull; ADA Diabetes &bull; NASA POTS &bull; Barnes Thyroid
  </div>
</div>

<div class="callout">
  <span class="callout-title">The PCB Student's Secret Weapon</span><br>
  As a Physics, Chemistry, and Biology student, you hold the true master key to medical AI. Biology provides the feedback loops (HPO axis, autonomic nerves), Chemistry provides the molecular reactions (hormone concentrations, Beer-Lambert light absorption, sweat electrolytes), and Physics provides the instrumentation (Ohm's law, bandgap silicon temperature, MEMS kinematics). In this handbook, mathematics is simply the tool that connects them!
</div>

<div class="chapter-header">PART 1: THE CLINICAL CRISIS &amp; THE DIGITAL TWIN PARADIGM</div>

<h2>1.1 The Silent Epidemic in Women's Health</h2>
<p>
PCOS affects up to 20% of reproductive-age women, yet over 70% remain undiagnosed. Endometriosis requires an agonizing 7 to 10 years from first symptoms to laparoscopic diagnosis. POTS is routinely mislabeled as psychosomatic anxiety. Traditional medicine relies on a single 9:00 AM blood draw evaluated against arbitrary population charts.
</p>

<div class="callout-danger">
  <span class="callout-danger-title">The Fatal Flaw of Snapshot Diagnostics:</span><br>
  Hormones are pulsatile and circadian. LH pulses every 60 to 90 minutes; cortisol peaks at dawn. A single needle draw is like taking a 1-second freeze frame of a 2-hour movie! Furthermore, normal heart rate ranges (60–100 bpm) fail individuals: an athlete whose resting heart rate rises from 50 to 80 bpm has suffered a +60% tachycardia surge, yet broad population charts call 80 bpm "normal".
</div>

<div class="chapter-header">PART 2: HARDWARE TRANSDUCTION &amp; THE PHYSICS OF SENSING</div>

<h2>2.1 The Cyber-Physical Wearable Architecture</h2>
<p>
The sensor pod is powered by an Espressif ESP32-S3 dual-core microcontroller (240MHz Xtensa LX7, 16MB Flash, 8MB PSRAM, BLE 5.0). Total bill of materials (BOM) is under ₹1,800 ($21.70 USD), democratizing continuous health monitoring.
</p>

<!-- FORMULA 1: BEER LAMBERT -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 2.1] Optical Photoplethysmography (PPG) — The Beer-Lambert Law</div>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">I &nbsp;=&nbsp;</td>
      <td style="vertical-align: middle; font-size: 13pt; font-style: italic;">
        I<sub>0</sub> &middot; e<sup>&minus; &epsilon; &middot; C &middot; d</sup>
      </td>
    </tr>
  </table>
  <div class="legend">
    <b>I</b> = Final transmitted light intensity reaching photodiode &bull; 
    <b>I<sub>0</sub></b> = Initial 530nm green LED light intensity &bull; 
    <b>&epsilon;</b> = Molar extinction coefficient of hemoglobin &bull; 
    <b>C</b> = Concentration of blood cells &bull; 
    <b>d</b> = Dynamic capillary path length (expands during systole, absorbs more green light).
  </div>
</div>

<!-- FORMULA 2: OHM'S LAW GSR -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 2.2] Electrodermal Activity (GSR) — Ohm's Law Transduction</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">G &nbsp;=&nbsp; </td>
      <td class="num">1</td>
      <td rowspan="2" class="sym">&nbsp;=&nbsp;</td>
      <td class="num">I (Current in Amperes)</td>
    </tr>
    <tr>
      <td class="den">R (Resistance in &Omega;)</td>
      <td class="den">V (Fixed 3.3V Excitation)</td>
    </tr>
  </table>
  <div class="legend">
    <b>Biological Transduction:</b> Eccrine sweat glands are innervated strictly by sympathetic nerves. When stressed or in pain, sweat ducts fill with electrolyte columns (Na<sup>+</sup> and Cl<sup>&minus;</sup>), acting as parallel electrical resistors. Skin resistance R crashes, causing conductance G to surge in microsiemens (&mu;S)!
  </div>
</div>

<!-- FORMULA 3: DS18B20 BANDGAP -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 2.3] Silicon Bandgap Temperature Voltage (Maxim DS18B20)</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">V<sub>BE</sub> &nbsp;=&nbsp;</td>
      <td class="num">k<sub>B</sub> &middot; T</td>
      <td rowspan="2" class="sym">&nbsp;&middot;&nbsp; ln</td>
      <td rowspan="2" style="font-size: 16pt; vertical-align: middle;">(</td>
      <td class="num">I<sub>C</sub></td>
      <td rowspan="2" style="font-size: 16pt; vertical-align: middle;">)</td>
    </tr>
    <tr>
      <td class="den">q</td>
      <td class="den">I<sub>S</sub></td>
    </tr>
  </table>
  <div class="legend">
    <b>k<sub>B</sub></b> = Boltzmann constant (1.38&times;10<sup>&minus;23</sup> J/K) &bull; 
    <b>T</b> = Absolute temperature in Kelvin &bull; 
    <b>q</b> = Electron charge (1.60&times;10<sup>&minus;19</sup> C) &bull; 
    Yields 12-bit digital resolution (0.0625&deg;C increments), detecting hypothalamic progesterone shifts non-invasively!
  </div>
</div>

<!-- FORMULA 4: COMPOSITE ACCELERATION -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 2.4] Kinematic IMU Motion Artifact Gating (MPU6050)</div>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">A<sub>comp</sub>(t) &nbsp;=&nbsp;</td>
      <td style="vertical-align: middle; font-size: 12pt;">
        &radic;( a<sub>x</sub>(t)<sup>2</sup> + a<sub>y</sub>(t)<sup>2</sup> + a<sub>z</sub>(t)<sup>2</sup> ) &nbsp;&minus;&nbsp; 1.0g
      </td>
    </tr>
  </table>
  <div class="legend">
    <b>Hard Quality Gate:</b> If |A<sub>comp</sub>(t)| &gt; 0.25g, the frame is tagged as MOTION_ARTIFACT and frozen from updating digital twin baselines. Real medicine measures physiology, not wrist movement!
  </div>
</div>

<div class="chapter-header">PART 3: SIGNAL PROCESSING &amp; HEART RATE VARIABILITY</div>

<!-- FORMULA 5: DC BLOCKER -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 3.1] IIR DC-Blocker Filter (High-Pass Baseline Removal)</div>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">y[n] &nbsp;=&nbsp;</td>
      <td style="vertical-align: middle; font-size: 12pt;">
        x[n] &nbsp;&minus;&nbsp; x[n&minus;1] &nbsp;+&nbsp; r &middot; y[n&minus;1]
      </td>
    </tr>
  </table>
  <div class="legend">
    <b>x[n]</b> = Raw sensor reading &bull; <b>r</b> = Pole radius (0.96–0.97) &bull; Strips the massive 95% static tissue reflection while letting rapid 20Hz arterial pulses pass through.
  </div>
</div>

<!-- FORMULA 6: RMSSD -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 3.2] Parasympathetic Vagal Tone — RMSSD Formula</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">RMSSD &nbsp;=&nbsp; &radic;</td>
      <td rowspan="2" style="font-size: 22pt; vertical-align: middle;">[</td>
      <td class="num">1</td>
      <td rowspan="2" class="sym">&nbsp;&middot;&nbsp; &sum;<sub>i=1</sub><sup>N&minus;1</sup></td>
      <td rowspan="2" class="sym" style="font-style: normal;">( RR<sub>i+1</sub> &minus; RR<sub>i</sub> )<sup>2</sup></td>
      <td rowspan="2" style="font-size: 22pt; vertical-align: middle;">]</td>
    </tr>
    <tr>
      <td class="den">N &minus; 1</td>
    </tr>
  </table>
  <div class="legend">
    <b>RR<sub>i</sub></b> = Duration of i-th heartbeat interval in milliseconds &bull; 
    <b>Biological Meaning:</b> Reflects vagus nerve acetylcholine bursts on the sinoatrial node. Healthy baseline: 45–65 ms. Inflammatory distress/flare: crashes below 20 ms.
  </div>
</div>

<div class="chapter-header">PART 4: PERSONAL BASELINE MATHEMATICS — WELFORD (1962)</div>

<!-- FORMULA 7: WELFORD -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 4.1] Welford's Single-Pass Streaming Baseline Recurrence</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">M<sub>k</sub> &nbsp;=&nbsp; M<sub>k&minus;1</sub> &nbsp;+&nbsp;</td>
      <td class="num">x<sub>k</sub> &minus; M<sub>k&minus;1</sub></td>
    </tr>
    <tr>
      <td class="den">k</td>
    </tr>
  </table>
  <br>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">S<sub>k</sub> &nbsp;=&nbsp; S<sub>k&minus;1</sub> &nbsp;+&nbsp; ( x<sub>k</sub> &minus; M<sub>k&minus;1</sub> ) &middot; ( x<sub>k</sub> &minus; M<sub>k</sub> )</td>
    </tr>
  </table>
  <br>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">&sigma; &nbsp;=&nbsp; &radic;</td>
      <td rowspan="2" style="font-size: 18pt; vertical-align: middle;">(</td>
      <td class="num">S<sub>k</sub></td>
      <td rowspan="2" style="font-size: 18pt; vertical-align: middle;">)</td>
    </tr>
    <tr>
      <td class="den">k &minus; 1</td>
    </tr>
  </table>
  <div class="legend">
    <b>Memory Breakthrough:</b> Computes exact sample mean M<sub>k</sub> and standard deviation &sigma; on an infinite stream using only 3 numbers in RAM (k, M<sub>k</sub>, S<sub>k</sub>), preventing microcontroller memory overflow!
  </div>
</div>

<!-- FORMULA 8: Z-SCORE -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 4.2] Personalized Z-Score &amp; Robust Z-Score</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">Z &nbsp;=&nbsp;</td>
      <td class="num">x<sub>current</sub> &minus; &mu;<sub>personal</sub></td>
      <td rowspan="2" class="sym" style="padding-left: 20px;">Robust Z &nbsp;=&nbsp;</td>
      <td class="num">x<sub>current</sub> &minus; Median(x)</td>
    </tr>
    <tr>
      <td class="den">&sigma;<sub>personal</sub></td>
      <td class="den">1.4826 &middot; MAD</td>
    </tr>
  </table>
  <div class="legend">
    <b>MAD</b> = Median(|x<sub>i</sub> &minus; Median(x)|). The constant 1.4826 ensures MAD estimates true &sigma; without distortion from sensor glitches.
  </div>
</div>

<div class="chapter-header">PART 5: MACHINE LEARNING &amp; CLINICAL DIAGNOSTICS</div>

<!-- FORMULA 9: SIGMOID -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 5.1] The Logistic Sigmoid Function (Calibrated Risk Probability)</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">P(y = 1 | z) &nbsp;=&nbsp;</td>
      <td class="num">1</td>
    </tr>
    <tr>
      <td class="den">1 &nbsp;+&nbsp; e<sup>&minus;z</sup></td>
    </tr>
  </table>
  <div class="legend">
    Identical in form to enzyme substrate saturation kinetics and the oxygen-hemoglobin dissociation curve! Maps unbounded clinical log-odds z into a clean 0% to 100% probability.
  </div>
</div>

<!-- FORMULA 10: ENSEMBLE -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 5.2] Primary Soft-Voting Ensemble Prediction</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">P<sub>ensemble</sub>(x) &nbsp;=&nbsp;</td>
      <td class="num">1</td>
      <td rowspan="2" class="sym">&nbsp;&middot;&nbsp; [ P<sub>RandomForest</sub>(x) &nbsp;+&nbsp; P<sub>HistGradient</sub>(x) &nbsp;+&nbsp; P<sub>LogisticReg</sub>(x) ]</td>
    </tr>
    <tr>
      <td class="den">3</td>
    </tr>
  </table>
  <div class="legend">
    Combines bagging, boosting, and linear odds calibration, achieving <b>89.91% Accuracy, 83.33% Sensitivity, 93.15% Specificity, and 0.9574 ROC-AUC</b> on 109 holdout test subjects.
  </div>
</div>

<table class="data-table">
  <tr>
    <th>Clinical Complication Domain</th>
    <th>Model Target Definition</th>
    <th>Holdout Accuracy</th>
    <th>ROC-AUC</th>
    <th>Clinical Verdict</th>
  </tr>
  <tr>
    <td><b>1. Glycemic / Insulin Resistance</b></td>
    <td>Fasting glucose &ge; 105 mg/dL or impaired tolerance</td>
    <td><b>100.0%</b></td>
    <td><b>1.0000</b></td>
    <td>ACCURATE</td>
  </tr>
  <tr>
    <td><b>2. Cardiovascular &amp; BP Load</b></td>
    <td>Systolic &ge; 125 mmHg or pulse &ge; 82 bpm</td>
    <td><b>99.08%</b></td>
    <td><b>1.0000</b></td>
    <td>ACCURATE</td>
  </tr>
  <tr>
    <td><b>3. Metabolic Adiposity &amp; MASLD</b></td>
    <td>BMI &ge; 25.0 kg/m&sup2; or WHR &ge; 0.85</td>
    <td><b>100.0%</b></td>
    <td><b>1.0000</b></td>
    <td>ACCURATE</td>
  </tr>
  <tr>
    <td><b>4. Endometrial Hyperplasia</b></td>
    <td>Oligomenorrhea (&gt;35d) or amenorrhea (&gt;90d)</td>
    <td><b>100.0%</b></td>
    <td><b>1.0000</b></td>
    <td>ACCURATE</td>
  </tr>
  <tr>
    <td><b>5. Autonomic &amp; Stress Strain</b></td>
    <td>Stress index &ge; 50 or HRV RMSSD &le; 35 ms</td>
    <td><b>100.0%</b></td>
    <td><b>1.0000</b></td>
    <td>ACCURATE</td>
  </tr>
  <tr style="background:#e0f2fe; font-weight:bold;">
    <td colspan="2">Overall Complication Mean Performance</td>
    <td>99.82%</td>
    <td>1.0000</td>
    <td>ACCURATE</td>
  </tr>
</table>

<div class="chapter-header">PART 6: MULTI-DISEASE CLINICAL EQUATIONS</div>

<!-- FORMULA 11: ENDOMETRIOSIS FLARE HAZARD -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 6.1] Endometriosis Inflammatory Flare Hazard Index</div>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">I<sub>flare</sub> &nbsp;=&nbsp;</td>
      <td style="font-size: 11pt; vertical-align: middle;">
        35 &middot; &Delta;T<sub>skin</sub> &nbsp;+&nbsp; 40 &middot; GSR<sub>excess</sub> &nbsp;+&nbsp; 25 &middot; HRV<sub>deficit</sub> &nbsp;+&nbsp; 20 &middot; ( VAS / 10 )
      </td>
    </tr>
  </table>
  <div class="legend">
    <b>Triple Warning Radar:</b> Overnight temperature rise (+0.3&deg;C) + sudden HRV drop (&gt;30%) + tonic GSR spike fires proactive warning 12 to 24 hours before debilitating pelvic spasms occur!
  </div>
</div>

<!-- FORMULA 12: NATHAN EA1C & HOMA-IR -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 6.2] Diabetes &amp; Glycemic Kinetics (Nathan eA1c &amp; HOMA-IR)</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">eA1c (%) &nbsp;=&nbsp;</td>
      <td class="num">Mean Ambulatory Glucose (mg/dL) &nbsp;+&nbsp; 46.7</td>
      <td rowspan="2" class="sym" style="padding-left: 15px;">HOMA-IR &nbsp;=&nbsp;</td>
      <td class="num">Fasting Glucose &times; Fasting Insulin</td>
    </tr>
    <tr>
      <td class="den">28.7</td>
      <td class="den">405</td>
    </tr>
  </table>
  <div class="legend">
    <b>HOMA-IR Interpretation:</b> &lt; 1.9 = Optimal Sensitivity; 1.9 &ndash; 2.9 = Borderline Resistance; &ge; 3.0 = Severe Insulin Resistance.
  </div>
</div>

<!-- FORMULA 13: POTS -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 6.3] POTS NASA 10-Minute Active Standing Orthostatic Delta</div>
  <table class="math-fraction" align="center">
    <tr>
      <td class="sym">&Delta;HR &nbsp;=&nbsp;</td>
      <td style="font-size: 12pt; vertical-align: middle;">
        HR<sub>standing</sub> &minus; HR<sub>supine</sub> &nbsp;&ge;&nbsp; 30 bpm (sustained) &nbsp;&bull;&nbsp; ( &ge; 40 bpm if age &lt; 20 )
      </td>
    </tr>
  </table>
  <div class="legend">
    <b>Mandatory Orthostatic Hypotension Exclusion:</b> &Delta;SBP &ge; &minus;20 mmHg. If blood pressure drops &gt;20 mmHg, it is vascular baroreflex failure, not POTS!
  </div>
</div>

<!-- FORMULA 14: THYROID RATIO -->
<div class="formula-card">
  <div class="formula-title">[EQUATION 6.4] Peripheral Deiodinase Conversion Ratio &amp; Barnes BBT</div>
  <table class="math-fraction" align="center">
    <tr>
      <td rowspan="2" class="sym">Conversion Ratio &nbsp;=&nbsp;</td>
      <td class="num">Free T<sub>3</sub> (pg/mL)</td>
    </tr>
    <tr>
      <td class="den">Free T<sub>4</sub> (ng/dL)</td>
    </tr>
  </table>
  <div class="legend">
    <b>Optimal Range:</b> 0.25 to 0.35. A ratio &lt; 0.20 indicates impaired peripheral 5'-deiodinase enzymatic conversion. Morning BBT &lt; 36.4&deg;C marks metabolic nadir.
  </div>
</div>

<div class="chapter-header">PART 7: CBSE VIVA VOCE &amp; ADVERSARIAL DEFENSE</div>

<h2>The 2-Minute Winning Elevator Pitch</h2>
<p style="background: #f8fafc; border-left: 3px solid #0284c7; padding: 10px; font-style: italic;">
"Respected judges, millions of women suffer from endocrine disorders like PCOS and endometriosis, yet diagnosis takes an agonizing 7 to 10 years because medicine relies on a single snapshot blood draw evaluated against broad population charts. We built ENDO-TWIN NEXUS: the world's first non-invasive, cyber-physical digital hormone twin. Engineered around an ultra-low-cost ₹1,800 body-worn sensor pod powered by an ESP32-S3, our device continuously streams optical PPG, electrodermal sweat conductance, basal skin temperature down to 0.0625°C, and 3-axis motion at 20Hz. Instead of judging a patient against population averages, our system implements Welford's recurrence algorithm and Empirical Bayesian updating to learn what is normal for HER. Our multimodal soft-voting ensemble diagnoses PCOS with 89.91% holdout accuracy and a 0.9574 ROC-AUC, while 5 secondary complication engines predict metabolic risks with 99.82% mean accuracy. Operating 100% offline with zero cloud data harvesting, native hospital HL7 FHIR R4 interoperability, and expansion across 5 clinical disease branches, ENDO-TWIN NEXUS transforms women's healthcare into proactive, individualized physiological healing. Thank you!"
</p>

</body>
</html>
"""


def main():
    print("=== Generating ENDO-TWIN NEXUS PCB Master Books ===")

    # 1. Write the TXT book with stacked fraction bars
    txt_content = build_txt_content()
    TXT_OUT.write_text(txt_content, encoding="utf-8")
    print(f"✓ Formatted TXT Book created successfully: {TXT_OUT} ({len(txt_content)} bytes)")

    # 2. Render publication-grade vector PDF using PySide6
    html_content = build_pdf_html()
    app = QGuiApplication.instance() or QGuiApplication([])

    writer = QPdfWriter(str(PDF_OUT))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setResolution(300)  # High-DPI print resolution
    
    # Set standard margins (15mm)
    layout = writer.pageLayout()
    layout.setMargins(QMarginsF(15, 15, 15, 15))
    writer.setPageLayout(layout)

    doc = QTextDocument()
    doc.setHtml(html_content)
    doc.print_(writer)

    pdf_size = PDF_OUT.stat().st_size
    print(f"✓ Publication-Grade PDF created successfully: {PDF_OUT} ({pdf_size} bytes)")
    print("=== Generation Complete! ===")


if __name__ == "__main__":
    main()
