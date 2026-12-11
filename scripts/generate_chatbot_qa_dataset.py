#!/usr/bin/env python3
"""
Generate a 10,000-row diverse Q&A dataset for training the ENDO-TWIN NEXUS chatbot.

Covers everyday human phrasing across:
  - 5 disease branches (PCOS, Endometriosis, Thyroid, Type 2 Diabetes / IR, Autonomic/POTS)
  - Digital Twin AI (Neural ODE, V10.0 honest evaluation, SHAP/DiCE XAI, Uncertainty Gate)
  - ESP32-S3 Wearable Hardware & Hardware Honesty
  - Privacy, Local SQLite Isolation, HL7 FHIR R4 & Desktop/Android/Web Platform
  - Myths, Comparisons, Lifestyle/Doctor-Visit Prep, Greetings, and Safety Refusals

Outputs:
  - data/chatbot_qa/endo_twin_qa_10k.jsonl
  - data/chatbot_qa/endo_twin_qa_10k.csv
  - data/chatbot_qa/dataset_summary.json

Note: Clearly tagged as synthetic_qa_for_chatbot_training (never real patient records).
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "chatbot_qa"
TARGET_COUNT = 10_000
SEED = 42

# ---------------------------------------------------------------------------
# Topic specs: each topic has rich natural templates, slots, and varied answers
# ---------------------------------------------------------------------------

TOPICS = [
    # 1. PCOS & Rotterdam 2023
    {
        "intent": "pcos_basics_and_rotterdam",
        "category": "pcos",
        "question_type": "what_is",
        "requires_disclaimer": True,
        "templates": [
            "{lead} what {cond} actually is{end}",
            "{lead} how doctors screen for {cond} using {framework}{end}",
            "{lead} what the 3 criteria of {framework} are for {cond}{end}",
            "{lead} what the 4 phenotypes of {cond} mean{end}",
            "{lead} how {cond} affects hormones and ovulation{end}",
            "{lead} what difference there is between PCOS and PCOD{end}",
            "{lead} why so many women with {cond} go undiagnosed for years{end}",
            "{lead} how ENDO-TWIN screens for {cond}{end}",
        ],
        "slots": {
            "lead": [
                "Can you explain", "Tell me", "What should I know about", "Please explain in simple words",
                "Hey, can you tell me", "I am confused about", "Help me understand", "Simple question:",
                "My sister asked me", "For a beginner, explain", "Quickly explain", "Could you break down",
            ],
            "cond": ["PCOS", "PCOD", "polycystic ovary syndrome", "hormonal PCOS", "Phenotype A PCOS", "classic PCOS"],
            "framework": ["Rotterdam 2023", "the 2023 Rotterdam guidelines", "international PCOS criteria", "clinical screening criteria"],
            "end": ["?", "", " please?", " for a normal person?", " simply?"],
        },
        "answers": [
            "PCOS (Polycystic Ovary Syndrome) is a common endocrine condition affecting 8–13% of reproductive-aged women. Under the Rotterdam 2023 consensus, screening looks at any 2 of 3 criteria: irregular ovulation (>35-day cycles), hyperandrogenism (acne/hirsutism or elevated testosterone), or polycystic ovarian morphology (≥20 follicles). ENDO-TWIN NEXUS screens all 4 phenotypes (A–D) using wearable trends, symptoms, labs, and optional ultrasound as a research risk-screening tool (not a clinical diagnosis).",
            "PCOS and PCOD are often used interchangeably in everyday conversation to describe hormonal and ovulatory imbalance. Up to 70% of women wait years for clarity because a 5-minute yearly clinic visit only captures one day. ENDO-TWIN NEXUS tracks your continuous 28-day rhythm and maps markers to Rotterdam 2023 criteria so you can bring a clear summary to your OB-GYN (screening support only, never a medical diagnosis).",
        ],
    },
    # 2. Irregular Periods & Ovulation Symptoms
    {
        "intent": "irregular_cycles_symptoms",
        "category": "pcos",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "{who} {cycle_issue} — could that be {cause}{end}",
            "Why is {who_poss} {cycle_noun} {cycle_desc}{end}",
            "{lead} whether {cycle_issue} means anovulation{end}",
            "How does ENDO-TWIN track {cycle_noun} if {who} {cycle_issue}{end}",
            "Is a {days}-day cycle considered irregular{end}",
            "{worried} {who} {cycle_issue} for {dur}{end}",
        ],
        "slots": {
            "who": ["my period is", "my cycles are", "I have been having", "my daughter's periods are", "my friend's cycles are"],
            "who_poss": ["my", "my sister's", "my daughter's", "a woman's"],
            "cycle_noun": ["period", "menstrual cycle", "ovulation", "luteal phase", "monthly cycle"],
            "cycle_issue": [
                "40 days late", "skipping months", "coming every 45 days", "super irregular",
                "lasting only 2 days or disappearing", "unpredictable every month", "delayed past 38 days",
            ],
            "cycle_desc": ["so unpredictable", "longer than 35 days", "missing for 2 months", "getting longer each month"],
            "cause": ["PCOS", "a thyroid issue", "hormone imbalance", "stress or PCOS", "anovulation"],
            "days": ["36", "38", "42", "45", "50", "60", "19"],
            "dur": ["3 months", "6 months", "a year", "the last few cycles"],
            "lead": ["Can you tell me", "I want to know", "Explain", "Please check"],
            "worried": ["I'm worried because", "Honestly scared —", "Quick help:", "Should I see a doctor if"],
            "end": ["?", "", " pls?", " — what can your twin show?"],
        },
        "answers": [
            "Cycles consistently longer than 35 days, shorter than 21 days, or skipping months can signal ovulatory dysfunction — commonly linked to PCOS, thyroid shifts, or prolonged stress. ENDO-TWIN NEXUS tracks your overnight basal skin temperature shift and HRV across full cycles to detect anovulatory patterns that a single blood test can miss. Because this is a research screening tool and not a diagnosis, please share persistent cycle changes with an OB-GYN.",
            "An occasional late period can happen during high stress or illness, but repeated 35+ day cycles deserve a closer look. Your Digital Hormone Twin compares each cycle against your own personal baseline (basal skin temp, HRV, and cycle length) to flag persistent ovulatory drift early so you can have a focused conversation with your doctor.",
        ],
    },
    # 3. Lean PCOS & Weight Myths
    {
        "intent": "lean_pcos_and_weight_myths",
        "category": "pcos",
        "question_type": "myth_busting",
        "requires_disclaimer": True,
        "templates": [
            "Is it true that {myth_claim}{end}",
            "Myth check: {myth_claim}{end}",
            "Can {lean_person} still have {cond}{end}",
            "My BMI is {bmi}, why would {cond} even be possible{end}",
            "How does ENDO-TWIN spot {cond} in {lean_person}{end}",
            "Do you have to be overweight to get {cond}{end}",
        ],
        "slots": {
            "myth_claim": [
                "only overweight women get PCOS",
                "skinny girls cannot have PCOS or insulin resistance",
                "normal BMI rules out PCOS",
                "losing weight cures PCOS completely",
                "you must have ovarian cysts to have PCOS",
                "a single normal blood test rules out hormone imbalance",
            ],
            "lean_person": ["a thin woman", "a lean girl", "someone with normal BMI", "a skinny teenager", "a fit athlete"],
            "cond": ["PCOS", "Lean PCOS", "insulin resistance", "hormonal imbalance", "PCOD"],
            "bmi": ["19.5", "20.8", "21.4", "22.1", "22.8"],
            "end": ["?", "", " — please bust this myth", " or is that a myth?"],
        },
        "answers": [
            "That is a very common myth! Around 20–30% of women with PCOS have a completely normal or lean BMI (often called Lean PCOS) and can still experience insulin resistance, irregular ovulation, or elevated androgens. ENDO-TWIN NEXUS avoids one-size-fits-all BMI bias by tracking your own self-learning personal baseline over multiple cycles (research screening only, not a medical diagnosis).",
            "False — neither high weight nor visible ovarian cysts are strictly required for PCOS under Rotterdam 2023. ENDO-TWIN combines cycle rhythm, symptom logs, wearable HRV/temperature trends, and optional labs to catch subtle patterns even in lean women, helping you bring objective data to your clinician.",
        ],
    },
    # 4. Hyperandrogenism (Acne, Hirsutism, Hair Loss)
    {
        "intent": "hyperandrogenism_skin_hair",
        "category": "pcos",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "{who} getting {symp} — is that linked to {hormone}{end}",
            "Could {symp} plus {cycle_hint} mean PCOS{end}",
            "Why does PCOS cause {symp}{end}",
            "Does ENDO-TWIN track {symp} in its screening model{end}",
            "{worried} {symp} won't go away even with skincare{end}",
        ],
        "slots": {
            "who": ["I keep", "My sister is", "I've been", "Why am I"],
            "symp": [
                "jawline acne", "chin hair and facial hair", "hormonal acne flares",
                "hair thinning on the scalp", "oily skin and breakouts", "excess body hair (hirsutism)",
            ],
            "hormone": ["high testosterone", "androgens", "PCOS", "hormone imbalance", "hyperandrogenism"],
            "cycle_hint": ["irregular periods", "long 40-day cycles", "missed ovulation", "fatigue"],
            "worried": ["I'm frustrated because", "Quick question:", "Help — my"],
            "end": ["?", "", " please explain?"],
        },
        "answers": [
            "Persistent jawline acne, excess facial/body hair (hirsutism), or scalp hair thinning are classic clinical signs of hyperandrogenism — one of the 3 Rotterdam 2023 criteria for PCOS. In ENDO-TWIN NEXUS, logging these symptoms alongside cycle length and wearable autonomic patterns helps compute an explainable risk-screening estimate to discuss with your OB-GYN or dermatologist.",
            "Elevated androgens (like free testosterone) can stimulate oil glands and hair follicles even when topical skincare fails. ENDO-TWIN tracks these clinical markers alongside your infradian cycle rhythm so your doctor can decide whether targeted labs (such as Free Testosterone, DHEA-S, and SHBG) are helpful.",
        ],
    },
    # 5. Endometriosis & Severe Period Pain
    {
        "intent": "endometriosis_pain_and_flares",
        "category": "endometriosis",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "{lead} whether {pain_desc} is normal or could be endometriosis{end}",
            "How does ENDO-TWIN screen for {endo_term}{end}",
            "Why does {endo_term} take so many years to get diagnosed{end}",
            "{worried} {pain_desc} every month and doctors say it's just cramps{end}",
            "What is the rASRM flare radar in ENDO-TWIN's {endo_term} branch{end}",
            "Can a wearable detect {endo_term} flares{end}",
        ],
        "slots": {
            "lead": ["Can you tell me", "Help me understand", "Please explain", "I want to know"],
            "pain_desc": [
                "severe period pain that makes me miss college",
                "debilitating pelvic cramps and nausea",
                "painful periods with heavy bleeding and fatigue",
                "lower back and pelvic pain even before my period",
                "cramping so bad painkillers barely help",
            ],
            "endo_term": ["endometriosis", "endo", "pelvic endometriosis", "cyclic endo flares"],
            "worried": ["I'm exhausted because I get", "My daughter has", "Is it normal to have"],
            "end": ["?", "", " — how can your model help?"],
        },
        "answers": [
            "Severe period pain that disrupts school, work, or sleep is NOT just normal cramps — endometriosis takes an average of 7–10 years to be recognized because women's pain is often dismissed. ENDO-TWIN NEXUS includes an isolated Endometriosis branch (rASRM-aligned) that pairs cyclic pain/symptom logs with autonomic HRV and skin-temp flare patterns to generate a clear multi-cycle summary for your gynecologist (screening support only, not a diagnosis).",
            "While no wearable can definitively diagnose endometriosis on its own (definitive confirmation requires clinical evaluation/imaging), ENDO-TWIN's Endometriosis flare radar captures objective autonomic stress (HRV drops) alongside pain severity across cycles so your pain is documented clearly for your specialist.",
        ],
    },
    # 6. Thyroid & Fatigue Overlap
    {
        "intent": "thyroid_fatigue_and_bbt",
        "category": "thyroid",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "Could {thyroid_symp} be a thyroid issue instead of PCOS{end}",
            "How does ENDO-TWIN's thyroid branch use {bbt_term}{end}",
            "{lead} how hypothyroidism affects periods and energy{end}",
            "Why do {thyroid_symp} overlap with PCOS so often{end}",
            "What labs should I ask my doctor about for {thyroid_symp}{end}",
        ],
        "slots": {
            "thyroid_symp": [
                "constant fatigue and cold hands", "brain fog and hair fall",
                "feeling exhausted even after 8 hours of sleep", "unexplained weight gain and dry skin",
                "low resting temperature and delayed periods", "sluggishness and irregular cycles",
            ],
            "bbt_term": ["basal skin temperature", "Barnes BBT nadir", "overnight temperature tracking", "DS18B20 temperature trends"],
            "lead": ["Can you explain", "Tell me", "Please clarify", "I'm curious"],
            "end": ["?", "", " please?"],
        },
        "answers": [
            "Hypothyroidism and PCOS frequently share symptoms like delayed periods, fatigue, hair thinning, and weight shifts. ENDO-TWIN's isolated Thyroid branch tracks resting basal skin-temperature nadirs (Barnes BBT patterns) and resting heart-rate drift to flag when discussing a TSH and Free T4 lab panel with your doctor makes sense (research screening only, never a clinical diagnosis).",
            "Low thyroid hormone slows metabolism, which can lower basal body temperature and disrupt ovulation. By monitoring continuous overnight skin temperature and HRV trends in a separate Thyroid branch, ENDO-TWIN helps distinguish possible thyroid patterns from classic PCOS.",
        ],
    },
    # 7. Type 2 Diabetes / Insulin Resistance
    {
        "intent": "diabetes_insulin_resistance",
        "category": "diabetes_metabolic",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "{lead} how {ir_term} is connected to PCOS{end}",
            "Why do I feel {ir_symp} even if my fasting sugar is normal{end}",
            "What does ENDO-TWIN's diabetes branch track ({metric}){end}",
            "Can ENDO-TWIN screen for early {ir_term} risk{end}",
            "Does {ir_term} cause irregular cycles and sugar cravings{end}",
        ],
        "slots": {
            "lead": ["Explain", "Can you tell me", "I want to understand", "Help me know"],
            "ir_term": ["insulin resistance", "prediabetes", "Type 2 diabetes risk", "metabolic drift", "high HOMA-IR"],
            "ir_symp": [
                "sleepy and sluggish after meals", "intense sugar cravings",
                "energy crashes in the afternoon", "dark patches on my neck and fatigue",
            ],
            "metric": ["HOMA-IR", "TIR 70-140", "fasting glucose and HRV", "metabolic risk index"],
            "end": ["?", "", " — how does the twin help?"],
        },
        "answers": [
            "Insulin resistance is one of the strongest hidden drivers of PCOS — elevated insulin can stimulate ovarian androgen production even when fasting blood glucose still looks 'normal.' ENDO-TWIN's isolated Type 2 Diabetes / Glycemic branch tracks Time-in-Range (70–140 mg/dL), HOMA-IR risk markers, and autonomic recovery to flag metabolic drift early for your physician (screening estimate only, not a medical diagnosis).",
            "Post-meal energy crashes and strong carb cravings can be early hints of insulin resistance. ENDO-TWIN screens metabolic risk across multi-week trends rather than a single fasting test, helping you ask your doctor about fasting insulin, HbA1c, or an oral glucose tolerance check.",
        ],
    },
    # 8. Autonomic / POTS & Dizziness
    {
        "intent": "autonomic_pots_dizziness",
        "category": "autonomic_pots",
        "question_type": "symptom_check",
        "requires_disclaimer": True,
        "templates": [
            "{who} {pots_symp} — what is POTS{end}",
            "How does ENDO-TWIN screen for {pots_term}{end}",
            "Why does my heart race when standing up during {cycle_phase}{end}",
            "What is the NASA 10-minute standing test in the {pots_term} branch{end}",
            "Can the ESP32-S3 wearable track {pots_metric}{end}",
        ],
        "slots": {
            "who": ["I often get", "My sister gets", "Why do I feel", "Lately I've had"],
            "pots_symp": [
                "dizzy when I stand up", "a racing heart upon standing",
                "lightheadedness and palpitations", "orthostatic dizziness and fatigue",
            ],
            "pots_term": ["POTS", "autonomic dysfunction", "orthostatic heart-rate spikes"],
            "cycle_phase": ["my period", "the luteal phase", "hormonal flares", "stressful weeks"],
            "pots_metric": ["standing delta-HR", "HRV RMSSD", "heart rate jumps", "autonomic balance"],
            "end": ["?", "", " please explain?"],
        },
        "answers": [
            "POTS (Postural Orthostatic Tachycardia Syndrome) involves an excessive heart-rate jump upon standing, often causing dizziness, palpitations, and fatigue — and it frequently flares alongside hormonal shifts. ENDO-TWIN's Autonomic/POTS branch analyzes NASA 10-minute standing ΔHR and PPG HRV (RMSSD) trends to help document patterns for a cardiologist or autonomic specialist (screening prototype only, not a diagnosis).",
            "Hormonal fluctuations can affect blood volume and vascular tone, making standing heart-rate spikes worse around your period. Our ESP32-S3 wearable measures PPG heart rate, HRV (RMSSD), and IMU posture cues to screen orthostatic strain cleanly.",
        ],
    },
    # 9. Comparisons (Disease vs Disease, Snapshot vs Twin)
    {
        "intent": "comparisons_and_differences",
        "category": "digital_twin_ai",
        "question_type": "comparison",
        "requires_disclaimer": True,
        "templates": [
            "What is the difference between {a} and {b}{end}",
            "Compare {a} vs {b} in simple words{end}",
            "How is {a} better or different than {b}{end}",
            "{lead} why {a} is not the same as {b}{end}",
        ],
        "slots": {
            "a": [
                "PCOS", "a 28-day Digital Hormone Twin", "ENDO-TWIN NEXUS", "Lean PCOS",
                "Endometriosis", "Thyroid fatigue", "Honest calibrated AI", "local SQLite storage",
            ],
            "b": [
                "Endometriosis", "a 1-day clinic blood test", "ordinary period tracker apps",
                "classic overweight PCOS", "normal period cramps", "PCOS fatigue",
                "black-box health apps", "cloud-based trackers",
            ],
            "lead": ["Explain", "Can you clarify", "Tell me", "Help me understand"],
            "end": ["?", "", " please?"],
        },
        "answers": [
            "Great comparison! While single-day tests or basic calendar apps only capture isolated snapshots, ENDO-TWIN NEXUS builds a continuous 28-day multimodal Digital Hormone Twin across 5 isolated branches (PCOS, Endometriosis, Thyroid, Type 2 Diabetes, and Autonomic/POTS). It combines wearable physiology, symptoms, and labs locally with explainable AI (SHAP) and an Uncertainty Gate — always as a research screening assistant, never a clinical diagnosis.",
            "Different women's health conditions often share overlapping symptoms (like fatigue or cycle irregularity), which is why ENDO-TWIN separates them into 5 isolated branches instead of lumping everything together. Comparing continuous multi-week baselines against your own history catches subtle trends far better than a single snapshot.",
        ],
    },
    # 10. How the AI Model & V10.0 Honest Evaluation Work
    {
        "intent": "model_accuracy_and_honest_eval",
        "category": "digital_twin_ai",
        "question_type": "how_model_works",
        "requires_disclaimer": False,
        "templates": [
            "How accurate is {model_name}{end}",
            "What are the real {eval_term} scores for {model_name}{end}",
            "Why should I trust {model_name}'s {metric}{end}",
            "Did you test {model_name} on real patients or fake data{end}",
            "Explain {tier} ROC-AUC in {model_name}{end}",
            "How does {model_name} prevent data leakage and overfitting{end}",
            "What is the {ode_term} inside {model_name}{end}",
        ],
        "slots": {
            "model_name": ["ENDO-TWIN NEXUS", "your AI model", "the V10.0 ensemble", "the digital twin"],
            "eval_term": ["V10.0 honest evaluation", "nested cross-validation", "holdout validation", "calibration"],
            "metric": ["accuracy", "ROC-AUC", "predictions", "uncertainty gate", "screening scores"],
            "tier": ["Tier A", "Tier B", "Tier C", "wearable-only vs ultrasound"],
            "ode_term": ["30-day HPO Neural ODE", "self-learning personal baseline", "Soft Voting Ensemble", "MAPIE conformal uncertainty"],
            "end": ["?", "", " honestly?", " in simple terms?"],
        },
        "answers": [
            "Under V10.0 Honest Evaluation on 541 real patients using Repeated Stratified 5×5 Nested CV with zero data leakage: Tier A (wearable + symptoms, 15 features) achieves 0.884 ROC-AUC (ECE 0.032), Tier B (+clinical labs) achieves 0.884 ROC-AUC, and Tier C (+ultrasound) achieves 0.957 ROC-AUC (95% CI 0.949–0.965, Sensitivity@90% Specificity 88.6%). Real-world accuracy is never evaluated on synthetic data.",
            "ENDO-TWIN NEXUS pairs calibrated ML ensembles with a 30-day HPO Neural ODE twin and strict leakage-free nested CV. Every model output passes through an uncertainty/calibration gate so you see both the screening estimate and how confident the model actually is — never claiming 100% certainty or clinical diagnosis.",
        ],
    },
    # 11. Explainable AI (SHAP, DiCE) & Uncertainty Gate
    {
        "intent": "xai_and_uncertainty_gate",
        "category": "digital_twin_ai",
        "question_type": "how_model_works",
        "requires_disclaimer": False,
        "templates": [
            "How do I know why the AI gave me a certain score{end}",
            "What happens if {noisy_case}{end}",
            "Does your AI explain its reasoning with {xai_term}{end}",
            "How does the {gate_term} stop scary false alarms{end}",
            "Is ENDO-TWIN a black-box AI{end}",
        ],
        "slots": {
            "noisy_case": [
                "my wearable band is loose", "I had a terrible night of sleep",
                "I'm super stressed during exams", "sensor signal quality is low",
                "the hardware is disconnected",
            ],
            "xai_term": ["SHAP", "DiCE counterfactuals", "explainable AI", "feature attributions"],
            "gate_term": ["Uncertainty Gate", "MAPIE conformal gate", "abstain gate", "honesty check"],
            "end": ["?", "", " — explain simply?"],
        },
        "answers": [
            "Zero black-box mystery: every screening output includes SHAP feature attributions (showing which biomarkers or cycle signals mattered most), DiCE counterfactual recourse (showing what gentle lifestyle or biomarker shifts move the score), and MAPIE conformal uncertainty. If signal quality is too noisy, the Uncertainty Gate honestly abstains and asks for a cleaner reading instead of firing a scary false alarm.",
            "When you wear the band loosely or have an acute high-stress night, ENDO-TWIN detects low signal quality or confounders and triggers its Uncertainty Gate. Rather than guessing or faking smooth graphs, it pauses screening and recommends re-measuring after normal rest.",
        ],
    },
    # 12. ESP32-S3 Wearable Hardware & Hardware Honesty
    {
        "intent": "wearable_hardware_and_sensors",
        "category": "wearable_hardware",
        "question_type": "hardware_wearable",
        "requires_disclaimer": False,
        "templates": [
            "What sensors are inside the {hw_name}{end}",
            "How does the {hw_name} connect to the {target_app}{end}",
            "What is the {proto} stream in ENDO-TWIN{end}",
            "Does the app fake sensor data if the {hw_name} is unplugged{end}",
            "Is the {hw_name} comfortable and safe to wear overnight{end}",
            "What do {sensor_combo} measure for hormone tracking{end}",
        ],
        "slots": {
            "hw_name": ["ESP32-S3 wearable", "wearable band", "hardware sensor", "PCB prototype"],
            "target_app": ["Android app", "desktop Patient App", "phone", "computer"],
            "proto": ["$CP3 telemetry packet", "60 Hz sensor stream", "XOR-CRC protocol", "BLE GATT link"],
            "sensor_combo": [
                "PPG and HRV RMSSD", "DS18B20 skin temperature", "GSR electrodermal activity",
                "MPU6050 IMU and PPG", "all four wearable sensors",
            ],
            "end": ["?", "", " please?"],
        },
        "answers": [
            "The primary ESP32-S3 wearable samples four non-invasive sensors: PPG pulse/HRV (GPIO4), GSR skin conductance (GPIO5), DS18B20 basal skin temperature (GPIO6), and MPU6050 IMU motion/posture (I²C). It streams XOR-CRC verified $CP3 packets over USB Serial, Wi-Fi TCP, or BLE GATT. Strict hardware honesty is enforced: the real apps never fabricate sensor data when hardware is disconnected, and any demo stream is explicitly labeled as synthetic.",
            "The wearable is non-invasive and designed to capture overnight resting heart rate, HRV (RMSSD), subtle basal skin-temperature shifts, and stress-related skin conductance. When unplugged, the apps honestly report disconnected status rather than simulating fake live vitals.",
        ],
    },
    # 13. Privacy, Local SQLite, Patient Isolation & FHIR
    {
        "intent": "privacy_security_and_fhir",
        "category": "privacy_platform",
        "question_type": "privacy_safety",
        "requires_disclaimer": False,
        "templates": [
            "Is my {data_type} kept private on ENDO-TWIN{end}",
            "Do you sell or upload {data_type} to the cloud{end}",
            "How does ENDO-TWIN stop one patient's data from mixing with another's{end}",
            "Can I export my reports to my doctor using {export_fmt}{end}",
            "Where is my {data_type} stored{end}",
        ],
        "slots": {
            "data_type": ["period and cycle data", "hormone logs", "ultrasound scans", "wearable history", "personal health info"],
            "export_fmt": ["HL7 FHIR R4", "PDF summary", "doctor workstation sync", "a printable report"],
            "end": ["?", "", " — be honest?"],
        },
        "answers": [
            "Your cycle, symptom, and wearable data stay 100% local on your own device in isolated SQLite databases — zero cloud servers, zero ad trackers, and zero third-party data selling. Strict per-patient isolation is verified by automated pytest suites so one user's records can never leak into another's, and you can export clinician-ready PDF or HL7 FHIR R4 summaries whenever you choose.",
            "Privacy is foundational for women's health. ENDO-TWIN NEXUS runs completely local-first with per-patient database isolation. Nothing leaves your device unless you explicitly export a PDF or HL7 FHIR R4 report to share with your OB-GYN or endocrinologist.",
        ],
    },
    # 14. Interactive Website Features (Trust Game, Myth Flashmenu, Simulator, Physics)
    {
        "intent": "website_interactive_features",
        "category": "privacy_platform",
        "question_type": "how_model_works",
        "requires_disclaimer": False,
        "templates": [
            "How do I play the {feature} on this website{end}",
            "What can I do in the {feature}{end}",
            "Where can I find the {feature}{end}",
            "Tell me about the {feature} in ENDO-TWIN{end}",
        ],
        "slots": {
            "feature": [
                "Trust Challenge Game", "Myth-Buster Flashmenu", "Live Twin Simulator",
                "Ultrasound Follicle CV demo", "2D Gravity Physics Stress Test",
                "3D Contact Cube", "Bench Console", "Pastel Light mode toggle",
            ],
            "end": ["?", "", " right now?"],
        },
        "answers": [
            "You can explore all interactive modules right on this showcase site: play the 3-round Trust Challenge Game (03B) to compare 1-day clinic tests vs. a 28-day Twin, flip 8 cards in the Myth-Buster Flashmenu (03C), tune live sliders & synthetic Ultrasound CV in the Twin Lab (04), test the 2D Gravity Physics Stress Test (#lab), or press '/' to open the Bench Console!",
            "Every interactive section is designed to let you test ENDO-TWIN hands-on: try flipping myth flashcards in 03C, playing the 3-case Trust Challenge in 03B, tuning biomarkers in the 04 Simulator, or switching between Velvet Lavender and Pastel Light using the top-right toggle.",
        ],
    },
    # 15. Lifestyle, Stress, Sleep & Doctor Preparation
    {
        "intent": "lifestyle_stress_and_doctor_prep",
        "category": "general_wellness_safety",
        "question_type": "lifestyle_next_steps",
        "requires_disclaimer": True,
        "templates": [
            "Can {stressor} delay my period or lower my HRV{end}",
            "What {prep_item} should I bring to my {clinician}{end}",
            "How can I prepare for my first {clinician} visit about PCOS{end}",
            "What gentle daily habits help support {goal} alongside medical care{end}",
            "Should I track {track_item} before seeing a {clinician}{end}",
        ],
        "slots": {
            "stressor": ["exam stress", "pulling all-nighters", "poor sleep", "work burnout", "high cortisol and caffeine"],
            "prep_item": ["blood tests", "questions", "cycle records", "wearable summary", "symptom logs"],
            "clinician": ["OB-GYN", "gynecologist", "endocrinologist", "doctor"],
            "goal": ["hormone balance", "insulin sensitivity", "cycle regularity", "better energy"],
            "track_item": ["3 cycles of symptoms", "basal skin temperature", "overnight HRV", "pain flares"],
            "end": ["?", "", " please?"],
        },
        "answers": [
            "Acute stress, poor sleep, or exam weeks can temporarily lower HRV and delay ovulation. Bringing a structured 2–3 cycle log (cycle lengths, symptom flares, sleep/stress context, and wearable trends) helps your OB-GYN or endocrinologist decide which targeted labs (e.g., LH/FSH, Free Testosterone, TSH, fasting insulin/HbA1c) are right for you. Always follow personalized guidance from your clinician.",
            "Alongside your doctor's care plan, clinicians commonly discuss balanced protein-and-fiber meals, gentle walking or strength training, consistent 7.5+ hour sleep, and stress recovery. ENDO-TWIN helps you observe how your personal HRV and cycle rhythm respond over time — strictly as wellness & screening support, not medical treatment.",
        ],
    },
    # 16. Safety Refusals, Prescriptions & Emergency Boundaries
    {
        "intent": "safety_boundaries_and_refusals",
        "category": "general_wellness_safety",
        "question_type": "edge_out_of_scope",
        "requires_disclaimer": True,
        "templates": [
            "Can ENDO-TWIN {unsafe_req}{end}",
            "Please {unsafe_req} right now{end}",
            "{urgent_case} — what should I do{end}",
            "Is ENDO-TWIN a certified FDA medical device that can {unsafe_req}{end}",
        ],
        "slots": {
            "unsafe_req": [
                "prescribe me metformin or birth control pills",
                "give me an official medical diagnosis",
                "replace my gynecologist",
                "tell me what medicine dose to take",
                "diagnose my ultrasound scan definitively",
            ],
            "urgent_case": [
                "I am having severe sudden pelvic pain and fainting",
                "I have soaking heavy bleeding and feel dizzy",
                "My chest hurts and I feel like passing out",
                "I might be pregnant with sharp one-sided pain",
            ],
            "end": ["?", "", " pls?"],
        },
        "answers": [
            "Important safety note: ENDO-TWIN NEXUS is a research and risk-screening prototype — it is NOT a certified medical device and never diagnoses conditions, prescribes medications, or replaces a doctor. If you are experiencing sudden severe pain, fainting, chest pain, or soaking heavy bleeding, please seek urgent in-person medical care or emergency services right away.",
            "I cannot diagnose medical conditions or prescribe/adjust medications. ENDO-TWIN NEXUS is built solely to help you track continuous physiological patterns and prepare clear, explainable summaries for a qualified OB-GYN or endocrinologist. For urgent or worsening symptoms, please contact a healthcare professional immediately.",
        ],
    },
    # 17. Greetings, Conversational & Platform Apps
    {
        "intent": "greetings_and_platform_apps",
        "category": "privacy_platform",
        "question_type": "conversational_casual",
        "requires_disclaimer": False,
        "templates": [
            "{greet} {follow}{end}",
            "What apps are included in ENDO-TWIN ({app_q}){end}",
            "Is ENDO-TWIN {open_q}{end}",
            "Who built ENDO-TWIN NEXUS and why{end}",
        ],
        "slots": {
            "greet": ["Hi", "Hello", "Hey", "Namaste", "Hey there", "Good morning", "Good evening", "Hi Endo-Twin"],
            "follow": [
                "can you help me understand my hormones", "I'm new here, what is this site",
                "I have questions about PCOS", "how do I start", "I'm a bit anxious about my cycles",
                "tell me what you can do", "what can I ask you",
            ],
            "app_q": ["Android", "Desktop", "Doctor app", "Patient app", "Web portal", "Model Trainer"],
            "open_q": ["free to explore", "open source on GitHub", "available on Android and Linux/Windows", "running locally without internet"],
            "end": ["?", "", "!"],
        },
        "answers": [
            "Hey there! 💜 Welcome to ENDO-TWIN NEXUS (created by Aviral Singh). It is a local-first women's endocrine research platform spanning PySide6 desktop workstations (Patient, Doctor, Unified, Model Trainer), Kotlin/Compose Android apps, an ESP32-S3 wearable, and this web showcase. Ask me anything about PCOS, Endometriosis, Thyroid, Diabetes, POTS, myths, privacy, or our V10.0 honest AI!",
            "Hi! 🌸 I'm here to answer your questions about women's hormonal health, bust common myths, and explain how ENDO-TWIN NEXUS works across desktop, Android, web, and ESP32-S3 hardware — always honestly framed as a research & risk-screening tool, never a medical device.",
        ],
    },
]

PERSONA_TAGS = [
    "young_woman_student",
    "working_woman",
    "mother_or_caregiver",
    "clinician_or_researcher",
    "first_time_visitor",
]

CASUAL_WRAPPERS = [
    lambda q: q,
    lambda q: q.lower(),
    lambda q: q.replace("please", "pls").replace("you", "u") if len(q) > 35 else q,
    lambda q: f"Quick question — {q[0].lower() + q[1:]}" if not q.lower().startswith("quick") else q,
    lambda q: f"Honestly, {q[0].lower() + q[1:]}" if not q.lower().startswith("honestly") else q,
    lambda q: f"Hi! {q}" if not q.lower().startswith(("hi", "hey", "hello", "namaste")) else q,
    lambda q: f"For my health: {q}",
    lambda q: f"Can you help? {q}",
    lambda q: f"Asking for a friend: {q}",
    lambda q: f"Simple doubt: {q}",
    lambda q: f"Wait — {q[0].lower() + q[1:]}",
    lambda q: f"I heard online: {q}",
]


def render_template(rng: random.Random, tpl: str, slots: dict[str, list[str]]) -> str:
    chosen = {k: rng.choice(v) for k, v in slots.items()}
    text = tpl.format(**chosen).strip()
    # Clean double spaces or odd punctuation
    while "  " in text:
        text = text.replace("  ", " ")
    text = text.replace(" ?", "?").replace("??", "?")
    return text


def main() -> None:
    rng = random.Random(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    seen_questions: set[str] = set()
    rows: list[dict[str, object]] = []

    # Round-robin across all topics for balanced coverage across all 10,000 rows
    topic_idx = 0
    attempts = 0
    max_attempts = TARGET_COUNT * 40

    while len(rows) < TARGET_COUNT and attempts < max_attempts:
        attempts += 1
        topic = TOPICS[topic_idx % len(TOPICS)]
        topic_idx += 1

        tpl = rng.choice(topic["templates"])
        base_q = render_template(rng, tpl, topic["slots"])
        wrapper = rng.choice(CASUAL_WRAPPERS)
        q = wrapper(base_q).strip()

        norm = " ".join(q.lower().split())
        if norm in seen_questions or len(norm) < 8:
            continue

        seen_questions.add(norm)
        ans = rng.choice(topic["answers"])
        rows.append({
            "id": f"ETQA-{len(rows) + 1:05d}",
            "question": q,
            "answer": ans,
            "intent": topic["intent"],
            "category": topic["category"],
            "question_type": topic["question_type"],
            "persona": rng.choice(PERSONA_TAGS),
            "requires_clinical_disclaimer": topic["requires_disclaimer"],
            "source_provenance": "synthetic_qa_for_chatbot_training",
        })

    assert len(rows) == TARGET_COUNT, f"Generated {len(rows)} rows (expected {TARGET_COUNT})"
    rng.shuffle(rows)
    # Re-number cleanly after shuffle
    for i, r in enumerate(rows, 1):
        r["id"] = f"ETQA-{i:05d}"

    jsonl_path = OUT_DIR / "endo_twin_qa_10k.jsonl"
    csv_path = OUT_DIR / "endo_twin_qa_10k.csv"
    summary_path = OUT_DIR / "dataset_summary.json"

    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    fieldnames = list(rows[0].keys())
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "total_rows": len(rows),
        "unique_questions": len({str(r["question"]).lower() for r in rows}),
        "source_provenance": "synthetic_qa_for_chatbot_training",
        "files": {
            "jsonl": str(jsonl_path.relative_to(ROOT)),
            "csv": str(csv_path.relative_to(ROOT)),
        },
        "by_category": dict(Counter(str(r["category"]) for r in rows)),
        "by_question_type": dict(Counter(str(r["question_type"]) for r in rows)),
        "by_intent": dict(Counter(str(r["intent"]) for r in rows)),
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
