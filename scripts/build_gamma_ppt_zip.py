#!/usr/bin/env python3
"""
ENDO-TWIN NEXUS — Dual-Speech-Synced Gamma.app Presentation Package Builder

Generates a ready-to-import ZIP archive for Gamma (gamma.app) strictly aligned
with `ENDO_TWIN_NEXUS_Dual_Speech_Aviral_Swapnil.pdf` (5-minute CBSE Senior
Science dual presentation by Aviral & Swapnil):
  1. 01_ENDO_TWIN_NEXUS_Dual_Speech_Deck.pptx    (12 slides synced 1:1 to [0:00–5:00] + Q&A Audit Trail)
  2. 02_ENDO_TWIN_NEXUS_Dual_Speech_Outline.docx (Heading-1 per slide for Gamma "Preserve exact text" import)
  3. 03_ENDO_TWIN_NEXUS_Dual_Speech_Cards.md     (Gamma Markdown with `---` card breaks + speaker cues)
  4. assets/                                     (Tier A vs Tier C chart + calibration_tier_a/c.png)
  5. README_HOW_TO_IMPORT_IN_GAMMA.txt           (Exact Gamma settings so Gamma preserves every fact)

Zero legacy/unused hardware or modules. All metrics loaded directly from
`models/trained/honest_eval.json`.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from docx import Document
from docx.shared import Inches as DocxInches, Pt as DocxPt, RGBColor as DocxRGB

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent.parent
HONEST_EVAL_PATH = ROOT / "models" / "trained" / "honest_eval.json"
MODELS_TRAINED_DIR = ROOT / "models" / "trained"
OUTPUT_ZIP = ROOT / "exports" / "ENDO_TWIN_NEXUS_Gamma_PPT_Import.zip"

# Clean Clinical Light palette (matches .gsd/SPEC.md & imports cleanly into Gamma)
C_BG = RGBColor(248, 250, 252)        # #F8FAFC
C_NAVY = RGBColor(15, 23, 42)         # #0F172A
C_SLATE = RGBColor(51, 65, 85)        # #334155
C_MUTED = RGBColor(100, 116, 139)     # #64748B
C_TEAL = RGBColor(13, 148, 136)       # #0D9488  (Aviral / Technical)
C_INDIGO = RGBColor(79, 70, 229)      # #4F46E5  (Swapnil / Clinical Context)
C_ALERT = RGBColor(220, 38, 38)       # #DC2626  (Live Watchdog / Crisis)
C_CARD = RGBColor(255, 255, 255)      # #FFFFFF
C_BORDER = RGBColor(226, 232, 240)    # #E2E8F0
C_HEADER_ROW = RGBColor(15, 23, 42)   # #0F172A
C_ALT_ROW = RGBColor(241, 245, 249)   # #F1F5F9
C_WHITE = RGBColor(255, 255, 255)


def load_honest_eval() -> dict[str, Any]:
    with open(HONEST_EVAL_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_tier_a_vs_c_chart(eval_data: dict[str, Any], out_path: Path) -> None:
    """Clean chart comparing ONLY Tier A and Tier C (exact metrics spoken in the dual speech)."""
    tiers = eval_data["tiers"]
    ta = tiers["tier_a"]["models"]["soft_voting_ensemble"]["metrics"]
    tc = tiers["tier_c"]["models"]["soft_voting_ensemble"]["metrics"]

    labels = [
        "Tier A\nWearable + Symptoms\n(Zero Blood, Zero Ultrasound)",
        "Tier C\n+ Ultrasound Follicle Data\n(Full Clinical Tier)",
    ]
    roc_vals = [ta["roc_auc"]["mean"], tc["roc_auc"]["mean"]]
    pr_vals = [ta["pr_auc"]["mean"], tc["pr_auc"]["mean"]]
    sens_vals = [
        ta["sensitivity_at_90_specificity"]["mean"],
        tc["sensitivity_at_90_specificity"]["mean"],
    ]

    x = np.arange(len(labels))
    width = 0.22

    fig, ax = plt.subplots(figsize=(9.6, 4.9), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    b1 = ax.bar(x - width, roc_vals, width, label="ROC-AUC", color="#0D9488")
    b2 = ax.bar(x, pr_vals, width, label="PR-AUC", color="#4F46E5")
    b3 = ax.bar(x + width, sens_vals, width, label="Sens @ 90% Spec", color="#0284C7")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.3f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=10,
                fontweight="bold",
                color="#0F172A",
            )

    ax.axhline(0.75, color="#DC2626", linestyle="--", linewidth=1.2, alpha=0.75, label="Clinical Gate: ROC-AUC ≥ 0.75")
    ax.set_ylabel("Score (541 Real Patients, 5×5 Stratified CV)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title(
        f"Honest Soft-Voting Ensemble: Tier A (ECE {ta['expected_calibration_error']['mean']:.3f}) vs Tier C (ECE {tc['expected_calibration_error']['mean']:.3f})",
        fontsize=11.5,
        fontweight="bold",
        color="#0F172A",
        pad=14,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10, fontweight="bold", color="#1E293B")
    ax.set_ylim(0.55, 1.05)
    ax.grid(axis="y", linestyle="-", alpha=0.25, color="#94A3B8")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.legend(loc="upper left", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9)

    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close(fig)


def build_dual_speech_slides(eval_data: dict[str, Any], assets: dict[str, Path]) -> list[dict[str, Any]]:
    ta = eval_data["tiers"]["tier_a"]["models"]["soft_voting_ensemble"]["metrics"]
    tc = eval_data["tiers"]["tier_c"]["models"]["soft_voting_ensemble"]["metrics"]
    n_patients = eval_data["evaluation_protocol"]["total_real_patients"]

    return [
        {
            "timing": "0:00 – 0:20",
            "speaker": "SWAPNIL",
            "part": "PART A • THE HOOK",
            "title": "ENDO-TWIN NEXUS",
            "subtitle": "Cyber-Physical Digital Hormone Twin  |  CBSE Senior Science Category",
            "layout": "cover",
            "stage_cue": "Both step to front of table. Aviral holds the ESP32-S3 wearable pod visibly in palm; Swapnil opens with eye contact.",
            "bullets": [
                "\"Your heart rate is normal — it's between 60 and 100 BPM.\"",
                "One textbook range covering a 15-year-old girl and a 60-year-old man alike.",
                "Technical Builder: Aviral (Hardware, Firmware, Math & AI)  |  Co-Presenter: Swapnil (Clinical Context, Demo Cues & Impact)",
                "Classification: SaMD Non-Invasive Pre-Screening Triage Prototype (Not a medical device).",
            ],
            "speech_cue": "SWAPNIL: \"Respected judges, let us start with a simple question. When was the last time you visited a doctor and they told you, 'Your heart rate is normal — it's between 60 and 100.' A 15-year-old girl and a 60-year-old man — same range, same textbook number.\"",
        },
        {
            "timing": "0:20 – 1:00",
            "speaker": "SWAPNIL",
            "part": "PART A • THE HEALTHCARE CRISIS",
            "title": "Why PCOS Diagnosis Takes 4 to 7 Years",
            "subtitle": "1 in 5 Indian women face PCOS — yet static snapshots miss 24-hour hormonal rhythms.",
            "layout": "bullets",
            "stage_cue": "Pause 1 full second after the 60–100 BPM hook. Transition to Aviral at the end of this slide.",
            "bullets": [
                "1 in 5 Indian Women: High prevalence of Polycystic Ovary Syndrome with an average 4–7 year diagnostic delay.",
                "The 9 AM Blood Test Flaw: Hormones pulse and shift across 24 hours — a single blood draw is one frozen photograph of a full movie.",
                "Ultrasound Access Gap: Expensive, intimidating for adolescents, and practically non-existent in rural health centres.",
                "Our Answer: Aviral engineered the complete hardware, math, and AI behind ENDO-TWIN NEXUS to pre-screen continuously and non-invasively.",
            ],
            "speech_cue": "SWAPNIL: \"Now imagine a young woman suffering from PCOS... A single blood test is like taking one photograph of a movie... To solve this crisis, my partner Aviral engineered and built the entire hardware, math, and AI behind ENDO-TWIN NEXUS.\"",
        },
        {
            "timing": "1:00 – 1:25",
            "speaker": "AVIRAL",
            "part": "PART B • HARDWARE ARCHITECTURE",
            "title": "The Under-₹1,800 ESP32-S3 Wearable Pod",
            "subtitle": "A personal digital twin that learns YOUR normal instead of a population textbook.",
            "layout": "bullets",
            "stage_cue": "Aviral steps slightly forward and lifts the ESP32-S3 wearable pod clearly for judges to see.",
            "bullets": [
                "Personal Digital Twin: Continuously learns what is normal for each unique body rather than comparing against generic 60–100 cutoffs.",
                "Under ₹1,800 (~$22 USD) BOM: Affordable, reproducible open-hardware wearable built around a dual-core ESP32-S3 microcontroller.",
                "20 Hz Continuous Telemetry: Streams 4 synchronized physiological channels every 50 ms ($CP3 CRC-verified packets, ~1.72M readings/day).",
                "Direct Live Connection: Streams straight into the local PySide6 Patient & Doctor Workstations with zero cloud dependency.",
            ],
            "speech_cue": "AVIRAL: \"Thank you, Swapnil. I'm Aviral, and I built ENDO-TWIN NEXUS — a wearable digital twin that learns what is normal for your unique body. This entire pod costs under ₹1,800 — about 22 dollars — built around the ESP32-S3 streaming four channels at 20 Hz.\"",
        },
        {
            "timing": "1:25 – 2:15",
            "speaker": "AVIRAL",
            "part": "PART B • FOUR PHYSIOLOGICAL CHANNELS",
            "title": "4 Synchronized Sensors on the Wearable Pod",
            "subtitle": "Point to each sensor on the pod in order as Aviral speaks.",
            "layout": "table",
            "stage_cue": "Aviral points to each of the 4 sensors on the physical pod as he names them.",
            "table": {
                "headers": ["#", "Channel / Sensor", "Technical Spec", "Hormonal / Clinical Signal"],
                "rows": [
                    ["1", "MAX30102 Optical PPG", "Red + IR LEDs, 100 Hz ADC, 4× avg, 18-bit", "Heart Rate & HRV — nervous system stress vs. recovery balance"],
                    ["2", "Autonomic Sympathetic Tone", "GSR (GPIO5) + PPG optical vasoconstriction", "Tracks sympathetic fight-or-flight arousal responses"],
                    ["3", "DS18B20 Skin Temp", "GPIO6 OneWire, 0.0625°C resolution", "Detects +0.3–0.5°C luteal progesterone shift (absent in anovulatory PCOS)"],
                    ["4", "MPU6050 6-DoF IMU", "0.25 g motion threshold ('Data Lie Detector')", "Freezes baseline tracking during movement so motion never corrupts data"],
                ],
            },
            "speech_cue": "AVIRAL: \"One — MAX30102 optical sensor... Two — Autonomic sympathetic tone... Three — DS18B20 temperature probe (0.0625°C)... Four — MPU6050 motion sensor: my data lie detector (0.25 g freeze).\"",
        },
        {
            "timing": "2:15 – 2:50",
            "speaker": "AVIRAL",
            "part": "PART C • STREAMING MATH",
            "title": "Welford's O(1) Algorithm & Robust Z-Scores",
            "subtitle": "Solving the 1.72 million readings/day memory challenge in 24 bytes per vital sign.",
            "layout": "bullets",
            "stage_cue": "Aviral sets the pod down and points to the 'My Digital Twin' tab on the laptop screen.",
            "bullets": [
                "The Data Problem: Sampling at 20 Hz generates >1.72 million readings every single day — impossible to buffer raw on a tiny microcontroller.",
                "Welford's Algorithm (1962): Updates running mean and variance one sample at a time using just 3 scalars (count, mean, m2) = 24 bytes per vital sign.",
                "Zero Overflow, Zero Data Loss: Constant O(1) memory with full numerical stability.",
                "Robust Z-Score (1.4826 × MAD): Uses Median Absolute Deviation from the personal baseline so transient glitches cannot fool the twin.",
            ],
            "speech_cue": "AVIRAL: \"Sampling 20 times a second generates over 1.7 million readings every single day... So I implemented Welford's Algorithm from 1962 — only 24 bytes of memory per vital sign — and a Robust Z-score using Median Absolute Deviation.\"",
        },
        {
            "timing": "2:50 – 3:15",
            "speaker": "AVIRAL",
            "part": "PART C • HONEST MACHINE LEARNING",
            "title": "Leakage-Free Weighted Soft-Voting AI Ensemble",
            "subtitle": "Audited on 541 real clinical records across 25 cross-validation folds.",
            "layout": "table",
            "stage_cue": "Swapnil switches the laptop display to the Doctor Cockpit as Aviral begins the ML explanation.",
            "table": {
                "headers": ["ML Design Pillar", "Exact Implementation", "Why It Matters Clinically"],
                "rows": [
                    ["Soft-Voting Ensemble", "Random Forest (2.0) + HistGradientBoosting (1.8) + L2 Logistic Regression (1.0)", "Combines nonlinear interactions with calibrated linear stability"],
                    ["Real Clinical Cohort", f"{n_patients} real patient records (PCOS_data.csv)", "Zero synthetic test data — evaluated strictly on real patients"],
                    ["Leakage-Free Audit", "Repeated Stratified 5×5 CV (25 folds)", "All imputation, scaling & calibration stay strictly inside training folds"],
                    ["Probability Calibration", "Sigmoid calibration verified by ECE", "Predicted risk % matches real-world probability — no crying wolf"],
                ],
            },
            "speech_cue": "AVIRAL: \"For screening, I trained a weighted soft-voting AI ensemble — Random Forest (2.0), Histogram Gradient Boosting (1.8), and L2 Logistic Regression (1.0) — on 541 real clinical patient records, with zero synthetic test data, audited across 25 folds.\"",
        },
        {
            "timing": "3:15 – 3:35",
            "speaker": "AVIRAL",
            "part": "PART C • VERIFIED PERFORMANCE",
            "title": "Tier A (0.884 AUC) & Tier C (0.957 AUC)",
            "subtitle": "Strong screening from wearable + symptoms alone; clinical precision with ultrasound.",
            "layout": "table_with_chart",
            "stage_cue": "Point to the Tier A and Tier C bars and calibration error (0.03) on screen.",
            "table": {
                "headers": ["Screening Tier", "Inputs Used", "ROC-AUC", "Calibration (ECE)", "Gate Verdict"],
                "rows": [
                    ["Tier A (Non-Invasive)", "Wearable vitals + symptoms only (0 blood, 0 ultrasound)", f"{ta['roc_auc']['mean']:.3f} ({ta['roc_auc']['ci_lower']:.3f}–{ta['roc_auc']['ci_upper']:.3f})", f"{ta['expected_calibration_error']['mean']:.3f} (~0.03)", "PASS"],
                    ["Tier C (Full Clinical)", "Tier A + lab biomarkers + ultrasound follicle data", f"{tc['roc_auc']['mean']:.3f} ({tc['roc_auc']['ci_lower']:.3f}–{tc['roc_auc']['ci_upper']:.3f})", f"{tc['expected_calibration_error']['mean']:.3f}", "PASS"],
                ],
            },
            "image": assets.get("tier_a_vs_tier_c"),
            "speech_cue": "AVIRAL: \"On Tier A — wearable vitals and symptoms, zero blood tests and zero ultrasound — ROC-AUC is 0.884 with calibration error 0.03. When our AI predicts 80% risk, roughly 80 of 100 patients genuinely have PCOS. With ultrasound in Tier C, ROC-AUC reaches 0.957.\"",
        },
        {
            "timing": "3:35 – 4:15",
            "speaker": "SWAPNIL → AVIRAL",
            "part": "PART D • LIVE WATCHDOG DEMO",
            "title": "LIVE DEMO: 'Zero Fake Data' Watchdog",
            "subtitle": "Watch the waveform flatline the instant Aviral unplugs the USB cable.",
            "layout": "bullets",
            "stage_cue": "DEMO MOMENT: Swapnil cues the test → Aviral unplugs USB → hold 3 seconds of silence pointing at flatline → Aviral plugs USB back in (recovers in 1–2s).",
            "bullets": [
                "The Industry Problem: Many consumer wearables keep animating a fake pulse even when resting on a wooden table.",
                "Two-Layer Watchdog: QTimer polls incoming packets every 1.5 seconds; after 3.0 seconds with no valid packet, the UI declares disconnect and flatlines.",
                "Firmware Skin-Contact Flag: ESP32-S3 sets ST_PPG_LOW immediately when optical skin contact drops.",
                "Instant Clean Recovery: Reconnecting USB restores live $CP3 waveforms cleanly within 1 to 2 seconds — Zero Fake Data.",
            ],
            "speech_cue": "SWAPNIL: \"Watch what happens when Aviral unplugs the sensor cable right now.\" [UNPLUG — 3s silence] AVIRAL: \"See that? 1.5-second poll, 3-second disconnect flatline, ST_PPG_LOW flag. In medicine, fake data kills.\" [REPLUG] \"And look — instant, clean signal recovery.\"",
        },
        {
            "timing": "4:15 – 4:35",
            "speaker": "SWAPNIL",
            "part": "PART E • PRIVACY & RURAL IMPACT",
            "title": "100% Offline Sovereignty & Rural Clinic Access",
            "subtitle": "Zero cloud servers, zero internet required, full DPDP Act compliance.",
            "layout": "bullets",
            "stage_cue": "Swapnil steps forward to frame privacy and rural healthcare impact.",
            "bullets": [
                "100% Offline Local SQLite (chrono_pcos.db): All telemetry, baselines, and clinical records stay strictly on the local laptop.",
                "Zero Cloud Exposure: No internet required and zero patient data ever leaves the device.",
                "India DPDP Act Compliant: Designed from day one for sovereign medical data privacy.",
                "Built for Rural Health Centres: Enables non-invasive pre-screening where endocrine labs and sonographers do not exist.",
            ],
            "speech_cue": "SWAPNIL: \"Equally critical is patient privacy. Everything runs 100% offline on local SQLite storage — zero cloud servers, no internet required, staying fully compliant with India's Digital Personal Data Protection Act, and practical for rural health centres.\"",
        },
        {
            "timing": "4:35 – 4:50",
            "speaker": "AVIRAL",
            "part": "PART E • AUDIT & CLINICAL HONESTY",
            "title": "Cryptographic Integrity & Honest Clinical Scope",
            "subtitle": "Tamper-evident dossiers, hospital interoperability, and transparent medical boundaries.",
            "layout": "dual_image",
            "stage_cue": "Aviral highlights SHA-256 PDF export, HL7 FHIR R4, and delivers the clinical honesty statement.",
            "bullets": [
                "SHA-256 Sealed PDF Dossiers: Every exported clinical report is cryptographically hashed so any tampering is mathematically detectable.",
                "HL7 FHIR R4 Export: Ready for standardized clinical interoperability.",
                "Complete Clinical Honesty: Does NOT measure hormones directly — tracks downstream autonomic, vascular, and thermal footprints. NOT a replacement for a gynaecologist.",
            ],
            "image_left": assets.get("calibration_tier_a"),
            "image_right": assets.get("calibration_tier_c"),
            "speech_cue": "AVIRAL: \"Every clinical dossier is sealed with a SHA-256 cryptographic hash, with standard HL7 FHIR R4 export. To be completely honest: this device does not measure hormones directly — it tracks their autonomic, vascular, and thermal footprints, and does not replace a gynaecologist.\"",
        },
        {
            "timing": "4:50 – 5:00",
            "speaker": "SWAPNIL & AVIRAL",
            "part": "PART E • CLOSING",
            "title": "A First Line of Defence Against Silent PCOS",
            "subtitle": "Affordable hardware  •  Personal baselines  •  Honest AI  •  Zero Fake Data",
            "layout": "cover",
            "stage_cue": "Swapnil delivers the closing line; both smile and finish the final thank-you together.",
            "bullets": [
                "Non-Invasive Pre-Screening Triage Tool: Flags endocrine risk years before irreversible metabolic complications set in.",
                "Under-₹1,800 ESP32-S3 Pod  +  24-Byte Welford Personal Twin  +  0.884 / 0.957 Audited AI.",
                "100% Offline SQLite Privacy  +  1.5s / 3.0s Zero Fake Data Watchdog  +  SHA-256 & FHIR R4.",
                "Thank You — We are excited to answer your questions!",
            ],
            "speech_cue": "SWAPNIL: \"It is a non-invasive pre-screening triage tool — a first line of defence combining affordable hardware, personal baselines, and honest AI to flag risk years before irreversible damage occurs.\" BOTH: \"Thank you — we are excited to answer your questions!\"",
        },
        {
            "timing": "Q&A BACKUP",
            "speaker": "AVIRAL & SWAPNIL",
            "part": "VIVA DEFENSE • 100% GROUNDED",
            "title": "Verified Codebase Audit Trail (Evaluator Proof)",
            "subtitle": "Every spoken claim maps directly to verified source code in this repository.",
            "layout": "table",
            "stage_cue": "Keep ready for Judge Q&A / Viva verification.",
            "table": {
                "headers": ["Spoken Technical Claim", "Verified Detail", "Repository Source Ground Truth"],
                "rows": [
                    ["ESP32-S3 Wearable @ 20 Hz", "PACKET_PERIOD_MS = 50 (~1.72M/day)", "hardware/esp32s3/.../endo_twin_wearable.ino:42"],
                    ["MAX30102 Red + IR PPG", "100 Hz ADC, 4× avg, 18-bit optical PPG", "endo_twin_wearable.ino:231–245"],
                    ["DS18B20 & Autonomic GSR", "GPIO6 OneWire (0.0625°C) + GPIO5 / PPG proxy", "endo_twin_wearable.ino:35–38, 58–59"],
                    ["MPU6050 Motion Gate (0.25 g)", "Freezes baseline update when motion >= 0.25", "src/signal_processing/ppg.py:207"],
                    ["Welford (24B) & Robust Z", "count/mean/m2 + 1.4826 × MAD scaling", "adaptive_model.py:26–38; personal_baseline.py:139–148"],
                    ["Soft-Voting & 541 Cohort", "RF(2.0)+HGB(1.8)+LR(1.0), 5×5 CV (25 folds)", "honest_eval.py:433–452; PCOS_data.csv"],
                    ["Tier A (0.884) & Tier C (0.957)", "Tier A AUC 0.8842 (ECE 0.0318); Tier C 0.9569", "models/trained/honest_eval.json"],
                    ["Watchdog (1.5s / 3.0s)", "QTimer 1500 ms + 3.0s timeout + ST_PPG_LOW", "desktop/patient_app/main.py:281–284, 6686–6694"],
                    ["Offline SQLite, SHA-256 & FHIR", "chrono_pcos.db + SHA-256 seal + FHIR R4", "history_store.py:26; pdf_clinical_dossier.py:32"],
                ],
            },
            "speech_cue": "Use during Judge Q&A: Swapnil handles clinical context/impact/privacy; Aviral handles hardware/firmware/Welford math/ML/watchdog and can open the exact file lines live.",
        },
    ]


def speaker_color(speaker: str) -> RGBColor:
    if "SWAPNIL" in speaker and "AVIRAL" in speaker:
        return C_ALERT if "→" in speaker else C_NAVY
    if "SWAPNIL" in speaker:
        return C_INDIGO
    return C_TEAL


def build_pptx(slides_spec: list[dict[str, Any]], out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = len(slides_spec)

    for idx, spec in enumerate(slides_spec, start=1):
        slide = prs.slides.add_slide(blank)
        accent = speaker_color(spec["speaker"])

        # Light canvas
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = C_BG
        bg.line.fill.background()

        # Top speaker-coded accent bar
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(0.11))
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent
        bar.line.fill.background()

        # Part eyebrow (left)
        eb = slide.shapes.add_textbox(Inches(0.75), Inches(0.30), Inches(7.5), Inches(0.32))
        ep = eb.text_frame.paragraphs[0]
        ep.text = spec["part"]
        ep.font.name = "Calibri"
        ep.font.size = Pt(11.5)
        ep.font.bold = True
        ep.font.color.rgb = accent

        # Speaker + Timestamp pill (top right)
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.65), Inches(0.24), Inches(3.93), Inches(0.38))
        pill.fill.solid()
        pill.fill.fore_color.rgb = accent
        pill.line.fill.background()
        pp = pill.text_frame.paragraphs[0]
        pp.alignment = PP_ALIGN.CENTER
        pp.text = f"{spec['speaker']}  |  [{spec['timing']}]"
        pp.font.name = "Calibri"
        pp.font.size = Pt(11.5)
        pp.font.bold = True
        pp.font.color.rgb = C_WHITE

        # Title
        tb = slide.shapes.add_textbox(Inches(0.75), Inches(0.66), Inches(11.83), Inches(0.62))
        ttf = tb.text_frame
        ttf.word_wrap = True
        tp = ttf.paragraphs[0]
        tp.text = spec["title"]
        tp.font.name = "Calibri"
        tp.font.size = Pt(34 if spec["layout"] == "cover" else 27)
        tp.font.bold = True
        tp.font.color.rgb = C_NAVY

        # Subtitle
        sb = slide.shapes.add_textbox(Inches(0.75), Inches(1.28), Inches(11.83), Inches(0.42))
        stf = sb.text_frame
        stf.word_wrap = True
        sp = stf.paragraphs[0]
        sp.text = spec["subtitle"]
        sp.font.name = "Calibri"
        sp.font.size = Pt(14.5)
        sp.font.color.rgb = C_MUTED

        layout = spec["layout"]

        if layout in ("cover", "bullets"):
            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(1.88), Inches(11.83), Inches(4.82))
            card.fill.solid()
            card.fill.fore_color.rgb = C_CARD
            card.line.color.rgb = C_BORDER
            card.line.width = Pt(1.0)

            btb = slide.shapes.add_textbox(Inches(1.05), Inches(2.14), Inches(11.2), Inches(4.3))
            btf = btb.text_frame
            btf.word_wrap = True
            for b_idx, bullet in enumerate(spec.get("bullets", [])):
                p = btf.paragraphs[0] if b_idx == 0 else btf.add_paragraph()
                p.text = f"•  {bullet}"
                p.font.name = "Calibri"
                p.font.size = Pt(16.5 if layout == "cover" else 16)
                p.font.color.rgb = C_SLATE
                p.space_after = Pt(15)

        elif layout == "table":
            tbl_spec = spec["table"]
            rows = len(tbl_spec["rows"]) + 1
            cols = len(tbl_spec["headers"])
            tbl_shape = slide.shapes.add_table(rows, cols, Inches(0.75), Inches(1.88), Inches(11.83), Inches(4.85))
            tbl = tbl_shape.table
            font_sz = Pt(10.5) if rows > 6 else Pt(12.5)

            for c_idx, h_text in enumerate(tbl_spec["headers"]):
                cell = tbl.cell(0, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_HEADER_ROW
                p = cell.text_frame.paragraphs[0]
                p.text = h_text
                p.font.name = "Calibri"
                p.font.size = font_sz
                p.font.bold = True
                p.font.color.rgb = C_WHITE

            for r_idx, row in enumerate(tbl_spec["rows"], start=1):
                for c_idx, val in enumerate(row):
                    cell = tbl.cell(r_idx, c_idx)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = C_CARD if r_idx % 2 == 1 else C_ALT_ROW
                    p = cell.text_frame.paragraphs[0]
                    p.text = str(val)
                    p.font.name = "Calibri"
                    p.font.size = font_sz
                    p.font.bold = (c_idx == 0)
                    p.font.color.rgb = C_NAVY if c_idx == 0 else C_SLATE

        elif layout == "table_with_chart":
            tbl_spec = spec["table"]
            rows = len(tbl_spec["rows"]) + 1
            cols = len(tbl_spec["headers"])
            tbl_shape = slide.shapes.add_table(rows, cols, Inches(0.75), Inches(1.82), Inches(11.83), Inches(1.42))
            tbl = tbl_shape.table

            for c_idx, h_text in enumerate(tbl_spec["headers"]):
                cell = tbl.cell(0, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = C_HEADER_ROW
                p = cell.text_frame.paragraphs[0]
                p.text = h_text
                p.font.name = "Calibri"
                p.font.size = Pt(11.5)
                p.font.bold = True
                p.font.color.rgb = C_WHITE

            for r_idx, row in enumerate(tbl_spec["rows"], start=1):
                for c_idx, val in enumerate(row):
                    cell = tbl.cell(r_idx, c_idx)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = C_CARD if r_idx % 2 == 1 else C_ALT_ROW
                    p = cell.text_frame.paragraphs[0]
                    p.text = str(val)
                    p.font.name = "Calibri"
                    p.font.size = Pt(11.5)
                    p.font.bold = (c_idx in (0, cols - 1))
                    p.font.color.rgb = C_TEAL if c_idx == cols - 1 else (C_NAVY if c_idx == 0 else C_SLATE)

            if spec.get("image") and Path(spec["image"]).exists():
                slide.shapes.add_picture(str(spec["image"]), Inches(2.55), Inches(3.40), height=Inches(3.45))

        elif layout == "dual_image":
            btb = slide.shapes.add_textbox(Inches(0.75), Inches(1.80), Inches(11.83), Inches(1.55))
            btf = btb.text_frame
            btf.word_wrap = True
            for b_idx, bullet in enumerate(spec.get("bullets", [])):
                p = btf.paragraphs[0] if b_idx == 0 else btf.add_paragraph()
                p.text = f"•  {bullet}"
                p.font.name = "Calibri"
                p.font.size = Pt(13.5)
                p.font.color.rgb = C_SLATE
                p.space_after = Pt(6)

            if spec.get("image_left") and Path(spec["image_left"]).exists():
                slide.shapes.add_picture(str(spec["image_left"]), Inches(0.85), Inches(3.45), width=Inches(5.6))
            if spec.get("image_right") and Path(spec["image_right"]).exists():
                slide.shapes.add_picture(str(spec["image_right"]), Inches(6.85), Inches(3.45), width=Inches(5.6))

        # Footer
        ft = slide.shapes.add_textbox(Inches(0.75), Inches(7.05), Inches(10.0), Inches(0.3))
        fp = ft.text_frame.paragraphs[0]
        fp.text = "ENDO-TWIN NEXUS  |  Aviral (Builder) & Swapnil (Co-Presenter)  |  SaMD Pre-Screening Triage Prototype"
        fp.font.name = "Calibri"
        fp.font.size = Pt(10)
        fp.font.color.rgb = C_MUTED

        pg = slide.shapes.add_textbox(Inches(11.5), Inches(7.05), Inches(1.1), Inches(0.3))
        pgp = pg.text_frame.paragraphs[0]
        pgp.alignment = PP_ALIGN.RIGHT
        pgp.text = f"{idx} / {total}"
        pgp.font.name = "Calibri"
        pgp.font.size = Pt(10)
        pgp.font.bold = True
        pgp.font.color.rgb = C_MUTED

        # Full dual-speech presenter cue & stage direction in slide notes
        notes_text = f"[{spec['timing']}] SPEAKER: {spec['speaker']}\nSTAGE CUE: {spec['stage_cue']}\n\nSPEECH LINE:\n{spec['speech_cue']}"
        slide.notes_slide.notes_text_frame.text = notes_text

    prs.save(str(out_path))


def build_docx(slides_spec: list[dict[str, Any]], out_path: Path) -> None:
    """Clean Heading-1 structured DOCX synced to the dual speech for Gamma 'Preserve exact text' import."""
    doc = Document()
    title = doc.add_heading("ENDO-TWIN NEXUS — Dual-Speech Presentation (Aviral & Swapnil)", level=0)
    title.runs[0].font.color.rgb = DocxRGB(15, 23, 42)
    intro = doc.add_paragraph(
        "Synced 1:1 with the 5-minute CBSE Dual-Presenter Exhibition Speech (Aviral & Swapnil). "
        "When importing into Gamma.app, select 'Preserve this exact text' and 'Card-by-card' so Gamma keeps every verified fact."
    )
    intro.runs[0].font.size = DocxPt(10)

    for idx, spec in enumerate(slides_spec, start=1):
        h = doc.add_heading(f"{spec['title']}", level=1)
        h.runs[0].font.color.rgb = DocxRGB(15, 23, 42)

        meta = doc.add_paragraph()
        r1 = meta.add_run(f"[{spec['timing']}]  {spec['speaker']}  •  {spec['part']}\n")
        r1.bold = True
        r1.font.color.rgb = DocxRGB(13, 148, 136)
        r2 = meta.add_run(spec["subtitle"])
        r2.italic = True

        for bullet in spec.get("bullets", []):
            doc.add_paragraph(bullet, style="List Bullet")

        if "table" in spec:
            tbl_spec = spec["table"]
            table = doc.add_table(rows=1, cols=len(tbl_spec["headers"]))
            table.style = "Light Grid Accent 1"
            for c_idx, h_text in enumerate(tbl_spec["headers"]):
                table.rows[0].cells[c_idx].text = h_text
            for row in tbl_spec["rows"]:
                r_cells = table.add_row().cells
                for c_idx, val in enumerate(row):
                    r_cells[c_idx].text = str(val)

        for img_key in ("image", "image_left", "image_right"):
            img_path = spec.get(img_key)
            if img_path and Path(img_path).exists():
                doc.add_picture(str(img_path), width=DocxInches(5.6))

    doc.save(str(out_path))


def build_gamma_markdown(slides_spec: list[dict[str, Any]], out_path: Path) -> None:
    """Gamma-native Markdown using `---` card breaks — strictly synced to the dual speech."""
    lines: list[str] = []
    for idx, spec in enumerate(slides_spec, start=1):
        if idx > 1:
            lines.append("\n---\n")
        lines.append(f"# {spec['title']}")
        lines.append(f"**{spec['part']}**  |  **{spec['speaker']}** `[{spec['timing']}]`")
        lines.append(f"*{spec['subtitle']}*\n")

        for bullet in spec.get("bullets", []):
            lines.append(f"- {bullet}")

        if "table" in spec:
            tbl = spec["table"]
            lines.append("")
            lines.append("| " + " | ".join(tbl["headers"]) + " |")
            lines.append("| " + " | ".join(["---"] * len(tbl["headers"])) + " |")
            for row in tbl["rows"]:
                lines.append("| " + " | ".join(str(v) for v in row) + " |")

        img_refs = []
        for k in ("image", "image_left", "image_right"):
            if spec.get(k) and Path(spec[k]).exists():
                img_refs.append(f"assets/{Path(spec[k]).name}")
        if img_refs:
            lines.append(f"\n> Visual from `assets/`: {', '.join(f'`{r}`' for r in img_refs)}")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_readme(out_path: Path) -> None:
    text = """========================================================================
ENDO-TWIN NEXUS — DUAL-SPEECH GAMMA.APP IMPORT PACKAGE (AVIRAL & SWAPNIL)
========================================================================

Synced 1:1 with `ENDO_TWIN_NEXUS_Dual_Speech_Aviral_Swapnil.pdf` (5:00 min):
  Slide 1  [0:00–0:20]  SWAPNIL           Title & 60–100 BPM Hook
  Slide 2  [0:20–1:00]  SWAPNIL           PCOS Crisis (1 in 5, 4–7 yr delay, 9 AM snapshot)
  Slide 3  [1:00–1:25]  AVIRAL            Under-₹1,800 ESP32-S3 Pod (20 Hz, 4 channels)
  Slide 4  [1:25–2:15]  AVIRAL            4 Sensors (MAX30102, Sympathetic, DS18B20, MPU6050 0.25g)
  Slide 5  [2:15–2:50]  AVIRAL            Welford's O(1) Algorithm (24B) & MAD Robust Z-Score
  Slide 6  [2:50–3:15]  AVIRAL            Weighted Soft-Voting Ensemble (541 real records, 25 folds)
  Slide 7  [3:15–3:35]  AVIRAL            Tier A (0.884 AUC, 0.03 ECE) & Tier C (0.957 AUC)
  Slide 8  [3:35–4:15]  SWAPNIL → AVIRAL  LIVE DEMO: 1.5s/3.0s 'Zero Fake Data' Watchdog
  Slide 9  [4:15–4:35]  SWAPNIL           100% Offline SQLite Privacy, DPDP Act & Rural Clinics
  Slide 10 [4:35–4:50]  AVIRAL            SHA-256 Sealed Dossiers, HL7 FHIR R4 & Clinical Scope
  Slide 11 [4:50–5:00]  SWAPNIL & AVIRAL  Closing: First Line of Defence + Thank You
  Slide 12 [Q&A BACKUP] AVIRAL & SWAPNIL  Verified Codebase Audit Trail (9 Ground-Truth Proofs)

CRITICAL GAMMA SETTING (SO GAMMA DOES NOT INVENT OR CHANGE CONTENT):
  Unzip this folder first, then choose ONE option:

  OPTION A (BEST — EXACT SLIDE-FOR-SLIDE WITH CHARTS & SPEAKER NOTES):
    1. In Gamma.app → Click "Import" → "Upload a file"
    2. Upload `01_ENDO_TWIN_NEXUS_Dual_Speech_Deck.pptx`
    3. Gamma imports all 12 slides, tables, charts, and speaker notes directly.

  OPTION B (BEST IF YOU WANT GAMMA AI STYLING WITHOUT CHANGING FACTS):
    1. Open `03_ENDO_TWIN_NEXUS_Dual_Speech_Cards.md` and copy all text
       (OR upload `02_ENDO_TWIN_NEXUS_Dual_Speech_Outline.docx`).
    2. In Gamma → "Create new (AI)" → "Paste in text" → "Presentation".
    3. IMPORTANT: Select **"Preserve this exact text"** (NOT "Generate")
       and **"Card-by-card"** (splits cleanly at each `---`).
    4. Drag charts from `assets/` onto Slide 7 (`tier_a_vs_tier_c_chart.png`)
       and Slide 10 (`calibration_tier_a.png`, `calibration_tier_c.png`).
"""
    out_path.write_text(text, encoding="utf-8")


def main() -> Path:
    eval_data = load_honest_eval()
    OUTPUT_ZIP.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="gamma_dual_speech_") as tmp:
        stage = Path(tmp)
        assets_dir = stage / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)

        assets_map: dict[str, Path] = {}
        for name in ("calibration_tier_a.png", "calibration_tier_c.png"):
            src = MODELS_TRAINED_DIR / name
            if src.exists():
                dst = assets_dir / name
                shutil.copy2(src, dst)
                assets_map[name.replace(".png", "")] = dst

        comp_chart = assets_dir / "tier_a_vs_tier_c_chart.png"
        generate_tier_a_vs_c_chart(eval_data, comp_chart)
        assets_map["tier_a_vs_tier_c"] = comp_chart

        slides_spec = build_dual_speech_slides(eval_data, assets_map)

        build_pptx(slides_spec, stage / "01_ENDO_TWIN_NEXUS_Dual_Speech_Deck.pptx")
        build_docx(slides_spec, stage / "02_ENDO_TWIN_NEXUS_Dual_Speech_Outline.docx")
        build_gamma_markdown(slides_spec, stage / "03_ENDO_TWIN_NEXUS_Dual_Speech_Cards.md")
        build_readme(stage / "README_HOW_TO_IMPORT_IN_GAMMA.txt")

        with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(stage.rglob("*")):
                if file_path.is_file():
                    zf.write(file_path, arcname=file_path.relative_to(stage))

    print(f"Created Dual-Speech Gamma ZIP: {OUTPUT_ZIP} ({OUTPUT_ZIP.stat().st_size / 1024:.1f} KB)")
    return OUTPUT_ZIP


if __name__ == "__main__":
    main()
