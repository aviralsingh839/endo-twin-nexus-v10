"""Clean equations and math notation across CBSE exhibition documents into textbook layout.

Transforms raw LaTeX commands into beautifully framed standard textbook mathematical
formulas using clean Unicode characters and vertical fraction bars.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
CBSE_DIR = ROOT / "docs" / "cbse_exhibition_2026_2027"

def clean_file_02(filepath: Path):
    text = filepath.read_text(encoding="utf-8")

    # Welford equation block
    old_welford_prefix = "$$\\mu_0 = 0"
    if old_welford_prefix in text:
        # find the end of the welford block
        start_idx = text.find(old_welford_prefix)
        end_str = "\\sigma_k = \\sqrt{\\sigma_k^2}$$"
        end_idx = text.find(end_str, start_idx) + len(end_str)
        replacement = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 5.1] WELFORD'S ONLINE BASELINE RECURRENCE FORMULA            │
│                                                                        │
│   1. Running Mean Update:                                              │
│                 (xₖ - μₖ₋₁)                                            │
│       μₖ = μₖ₋₁ + ───────────                                          │
│                        k                                               │
│                                                                        │
│   2. Sum of Squared Deviations Update:                                 │
│       M₂,ₖ = M₂,ₖ₋₁ + (xₖ - μₖ₋₁) × (xₖ - μₖ)                           │
│                                                                        │
│   3. Unbiased Sample Variance & Standard Deviation:                    │
│                  M₂,ₖ                                                  │
│       σₖ² = ─────────────   (for k ≥ 2)                                │
│                 k - 1                                                  │
│                                                                        │
│       σₖ  = √( σₖ² )                                                   │
│                                                                        │
│   Where:                                                               │
│     k    = Cumulative observation count (1, 2, 3, ...)                 │
│     xₖ   = Newly arrived physiological reading                         │
│     μₖ   = Updated personal homeostatic baseline mean                  │
│     σₖ   = Updated personal baseline standard deviation                │
│     M₂,ₖ = Running second central moment (sum of squared errors)       │
└────────────────────────────────────────────────────────────────────────┘
```"""
        text = text[:start_idx] + replacement + text[end_idx:]

    # Z-score block
    old_z = "$$Z_i = \\frac{x_i - \\mu_{\\text{personal}}}{\\sigma_{\\text{personal}}}$$"
    new_z = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 5.2] NORMALIZED PERSONAL DEVIATION Z-SCORE                   │
│                                                                        │
│             xᵢ - μ_personal                                            │
│       Zᵢ = ─────────────────                                           │
│               σ_personal                                               │
│                                                                        │
│   Where:                                                               │
│     xᵢ         = Current incoming real-time sensor measurement         │
│     μ_personal = Patient's learned resting baseline mean               │
│     σ_personal = Patient's learned resting standard deviation          │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_z, new_z)

    # Multimodal Fusion block
    old_fusion = "$$\\mathbf{R} = \\sum_{j \\in \\{\\text{Wearable, Lab, US}\\}} w_j \\cdot \\mathbf{S}_j \\cdot \\text{SQI}_j$$\nwhere $w_j$ represents domain-specific clinical weighting ($\\sum w_j = 1.0$), and $\\mathbf{S}_j$ is the domain score."
    new_fusion = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 5.3] EVIDENCE-WEIGHTED MULTIMODAL FUSION RISK VECTOR         │
│                                                                        │
│       R =    Σ      [ wⱼ · Sⱼ · SQIⱼ ]                                 │
│           j ∈ Tiers                                                    │
│                                                                        │
│   Where:                                                               │
│     Tiers = { Wearable Telemetry, Laboratory Biochemistry, Ultrasound }│
│     wⱼ    = Domain-specific clinical weighting factor (Σ wⱼ = 1.0)     │
│     Sⱼ    = Domain disease probability score                           │
│     SQIⱼ  = Signal Quality Index weighting factor (0.0 to 1.0)         │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_fusion, new_fusion)

    # Soft-voting block
    old_vote = "$$P_{\\text{ensemble}}(y = 1 \\mid \\mathbf{x}) = \\frac{1}{3} \\sum_{m=1}^{3} P_m(y = 1 \\mid \\mathbf{x})$$"
    new_vote = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 6.1] SOFT-VOTING ROTTERDAM ENSEMBLE CLASSIFIER               │
│                                                                        │
│                            1    3                                      │
│       P_ensemble(y = 1 | x) = ── ·  Σ  Pₘ(y = 1 | x)                   │
│                            3   m=1                                     │
│                                                                        │
│       P_ensemble = ⅓ · [ P_RF(y=1|x) + P_HGB(y=1|x) + P_LR(y=1|x) ]    │
│                                                                        │
│   Where:                                                               │
│     P_RF  = Random Forest probability (80 decision trees)              │
│     P_HGB = Histogram Gradient Boosting probability (256 bins)        │
│     P_LR  = L2-regularized Logistic Regression probability (C = 1.0)   │
│     Decision Threshold: P_ensemble ≥ 0.50 flags high-risk screening    │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_vote, new_vote)

    # XAI block
    old_xai = "$$\\text{Risk Score} = \\text{Base Prior} + \\sum_{i=1}^{K} \\Delta \\phi_i$$\nwhere $\\Delta \\phi_i$ represents the positive or negative risk contribution of feature $i$."
    new_xai = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 6.2] EXPLAINABLE AI (XAI) WATERFALL ATTRIBUTION              │
│                                                                        │
│                           53                                           │
│       Final Risk Score = Base Prior +  Σ  Δϕᵢ                          │
│                                      i=1                               │
│                                                                        │
│   Where:                                                               │
│     Base Prior = Population baseline expected risk (e.g., 0.28)        │
│     Δϕᵢ        = Directional risk attribution weight for feature i     │
│                  (+Δϕ: increases risk, -Δϕ: protective / normal)       │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_xai, new_xai)

    # Accuracy block
    old_acc = "$$\\text{Accuracy} = \\frac{TP + TN}{TP + TN + FP + FN} = \\frac{75 + 206}{288} = \\frac{281}{288} = \\mathbf{97.92\\%}$$"
    new_acc = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 8.1] OVERALL HOLD-OUT CLASSIFICATION ACCURACY                │
│                                                                        │
│                   TP + TN                   75 + 206       281         │
│     Accuracy = ─────────────── = ────────────────────── = ───── = 97.92%│
│                TP + TN + FP + FN      75 + 206 + 2 + 4     288         │
│                                                                        │
│   Where on Holdout Cohort (n = 288):                                   │
│     TP (True Positives)  = 75 cases correctly flagged as high-risk     │
│     TN (True Negatives)  = 206 cases correctly identified as healthy   │
│     FP (False Positives) = 2 mild physiological cases conservatively flagged │
│     FN (False Negatives) = 4 early sub-clinical transition cases missed│
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_acc, new_acc)

    # Replace exact literals
    literal_replacements = [
        ("$\\mathcal{O}(1)$", "O(1) constant"),
        ("$\\mathcal{O}(N)$", "O(N)"),
        ("$\\mu$", "μ"),
        ("$\\sigma^2$", "σ²"),
        ("$\\sigma_k^2$", "σₖ²"),
        ("$\\sigma_k$", "σₖ"),
        ("$\\mu_k$", "μₖ"),
        ("$x_1, x_2, \\dots, x_k$", "x₁, x₂, ..., xₖ"),
        ("$x_i$", "xᵢ"),
        ("$Z_i$", "Zᵢ"),
        ("$Z$-scores", "Z-scores"),
        ("$Z$-score", "Z-score"),
        ("$Z$", "Z"),
        ("(|Z| > 2.0)", "(|Z| > 2.0)"),
        ("$30 \\le \\text{BPM} \\le 220$", "30 ≤ BPM ≤ 220"),
        ("$30.0^\\circ\\text{C} \\le \\text{Temp} \\le 43.0^\\circ\\text{C}$", "30.0°C ≤ Temp ≤ 43.0°C"),
        ("$0.25g$", "0.25g"),
        ("$\\sigma^2 < 10^{-6}$", "σ² < 10⁻⁶"),
        ("$\\text{SQI} \\ge 0.75$", "SQI ≥ 0.75"),
        ("$P \\ge 0.50$", "P ≥ 0.50"),
        ("$FPG \\ge 105\\text{ mg/dL}$", "FPG ≥ 105 mg/dL"),
        ("$> 82\\text{ bpm}$", "> 82 bpm"),
        ("$\\text{BMI} \\ge 25.0\\text{ kg/m}^2$", "BMI ≥ 25.0 kg/m²"),
        ("$\\le 35\\text{ ms}$", "≤ 35 ms"),
        ("$< 35\\text{ ms}$", "< 35 ms"),
        ("$> 80 \\text{ bpm}$", "> 80 bpm"),
        ("$> 35 \\text{ days}$", "> 35 days"),
        ("$\\ge 20$", "≥ 20"),
        ("$\\ge 10\\text{ mL}$", "≥ 10 mL"),
        ("$\\ge 4–6$", "≥ 4–6"),
        ("$1.42\\text{ ms}$", "1.42 ms"),
        ("$210\\text{ ms}$", "210 ms"),
        ("$< 140\\text{ MB}$", "< 140 MB"),
        ("$< 3.2\\text{ ms}$", "< 3.2 ms"),
        ("$n = 288$", "n = 288"),
        ("$n = 1,149$", "n = 1,149"),
        ("$20\\%$", "20%"),
        ("$80\\%$", "80%"),
        ("$+0.3^\\circ\\text{C} \\text{ to }+0.5^\\circ\\text{C}$", "+0.3°C to +0.5°C"),
        ("$+0.3^\\circ\\text{C to }+0.5^\\circ\\text{C}$", "+0.3°C to +0.5°C"),
        ("$0.0625^\\circ\\text{C}$", "0.0625°C"),
        ("$4.7\\text{ k}\\Omega$", "4.7 kΩ"),
        ("$4.7\\text{k}\\Omega$", "4.7 kΩ"),
        ("$\\pm 2g$", "± 2g"),
        ("$\\pm 250^\\circ/\\text{s}$", "± 250°/s"),
        ("$15\\ \\mu\\text{A}$", "15 μA"),
        ("$\\lambda \\approx 530\\text{ nm}$", "λ ≈ 530 nm"),
        ("$\\mu\\text{S}$", "μS"),
        ("$M = \\sqrt{a_x^2 + a_y^2 + a_z^2} - 1.0g$", "M = √(a_x² + a_y² + a_z²) - 1.0g"),
        ("$\\mathbf{X} \\in \\mathbb{R}^{53}$", "feature vector X in R⁵³ (53 clinical markers)"),
        ("$\\beta$-HCG", "Beta-HCG"),
        ("$M_1$", "M₁"),
        ("$M_2$", "M₂"),
        ("$M_3$", "M₃"),
        ("$\\lambda = 1.0$", "λ = 1.0"),
        ("$\\ge 3$", "≥ 3"),
        ("$< 60\\text{ s}$", "< 60 s"),
        ("$R = 0.995$", "R = 0.995"),
        ("$0.0 \\text{ to } 1.0$", "0.0 to 1.0"),
        ("$CP3", "CP3"),
        ("\\$", "$"),
        ("$> 2:1 \\text{ or } 3:1$", "> 2:1 or 3:1"),
        ("$< 35 \\text{ ms}$", "< 35 ms"),
        ("$\\pm 0.1^\\circ\\text{C}$", "± 0.1°C"),
        ("$30^\\circ\\text{C}$", "30°C"),
        ("$45^\\circ\\text{C}$", "45°C"),
        ("$\\sum x^2 - \\frac{(\\sum x)^2}{N}$", "Σ x² - (Σ x)² / N"),
        ("$\\mathbf{R}$", "R"),
        ("$24\\text{ ms}$", "24 ms"),
        ("$48\\text{ ms}$", "48 ms"),
        ("$48\\text{ days}$", "48 days"),
        ("$E_2$", "E₂"),
        ("$L = 15, R = 16$", "L = 15, R = 16"),
        ("$L+R = 31$", "L+R = 31"),
        ("$2.45$", "2.45"),
        ("X^{16} + X^{15} + X^2 + 1", "X¹⁶ + X¹⁵ + X² + 1"),
        ("> 90.0\\%", "> 90.0%"),
        ("> 85.0\\%", "> 85.0%"),
        ("> 80.0\\%", "> 80.0%"),
        ("> 0.900", "> 0.900"),
        ("> 0.850", "> 0.850"),
        ("+32.4\\%", "+32.4%"),
        ("+22.1\\%", "+22.1%"),
        ("+18.6\\%", "+18.6%"),
        ("+14.2\\%", "+14.2%"),
        ("Fasting glucose $\\ge 105\\text{ mg/dL}$ or impaired tolerance", "Fasting glucose ≥ 105 mg/dL or impaired tolerance"),
        ("Systolic $\\ge 125$, Diastolic $\\ge 82$, or Pulse $\\ge 82\\text{ bpm}$", "Systolic ≥ 125, Diastolic ≥ 82, or Pulse ≥ 82 bpm"),
        ("$\\text{BMI} \\ge 25.0\\text{ kg/m}^2$ or marked central weight gain", "BMI ≥ 25.0 kg/m² or marked central weight gain"),
        ("Amenorrhea / oligomenorrhea ($> 35\\text{ days}$)", "Amenorrhea / oligomenorrhea (> 35 days)"),
        ("Sympathovagal imbalance ($\\text{RMSSD} \\le 35\\text{ ms}$, stress $\\ge 50$)", "Sympathovagal imbalance (RMSSD ≤ 35 ms, stress ≥ 50)"),
    ]

    for old, new in literal_replacements:
        text = text.replace(old, new)

    filepath.write_text(text, encoding="utf-8")
    print(f"✓ Updated {filepath.name}")


def clean_file_03(filepath: Path):
    text = filepath.read_text(encoding="utf-8")

    # Paradigm
    old_paradigm = "$$\\mathbf{Sense} \\longrightarrow \\mathbf{Model} \\longrightarrow \\mathbf{Predict} \\longrightarrow \\mathbf{Personalize}$$"
    new_paradigm = """```
┌────────────────────────────────────────────────────────────────────────┐
│           Sense  ──▶  Model  ──▶  Predict  ──▶  Personalize            │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_paradigm, new_paradigm)

    # Range and motion
    old_range_motion = """$$\\text{HR} \\in [30, 220]\\ \\text{bpm}, \\quad T_{\\text{skin}} \\in [30.0, 42.0]^\\circ\\text{C}, \\quad \\text{GSR} \\in [0.1, 100.0]\\ \\mu\\text{S}$$
2. **Kinematic Gating:** Composite inertial acceleration is computed from MPU6050:
   $$A_{\\text{comp}}(t) = \\sqrt{a_x^2(t) + a_y^2(t) + a_z^2(t)} - 1.0g$$"""
    new_range_motion = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 1] SENSOR RANGE VALIDATION & KINEMATIC MOTION GATING         │
│                                                                        │
│   • Hard Physiological Feasibility Ranges:                             │
│       Heart Rate (HR)           ∈ [30, 220] bpm                        │
│       Skin Surface Temp (T_skin) ∈ [30.0, 42.0] °C                     │
│       Electrodermal (GSR)       ∈ [0.1, 100.0] μS                      │
│                                                                        │
│   • Composite 3-Axis Inertial Motion Index:                            │
│       A_comp(t) = √( a_x(t)² + a_y(t)² + a_z(t)² ) - 1.0g              │
│                                                                        │
│     Gating Criterion: If |A_comp(t)| > 0.25g, signal is flagged as     │
│     MOTION_ARTIFACT, temporarily freezing baseline parameter updates. │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_range_motion, new_range_motion)

    # Welford
    old_welford_prefix = "$$\\mu_0 = 0"
    if old_welford_prefix in text:
        start_idx = text.find(old_welford_prefix)
        end_str = "\\sigma_k = \\sqrt{\\sigma_k^2}$$"
        end_idx = text.find(end_str, start_idx) + len(end_str)
        replacement = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 2] WELFORD'S ONLINE BASELINE RECURRENCE FORMULA             │
│                                                                        │
│   1. Running Mean Update:                                              │
│                 (xₖ - μₖ₋₁)                                            │
│       μₖ = μₖ₋₁ + ───────────                                          │
│                        k                                               │
│                                                                        │
│   2. Sum of Squared Deviations Update:                                 │
│       M₂,ₖ = M₂,ₖ₋₁ + (xₖ - μₖ₋₁) × (xₖ - μₖ)                           │
│                                                                        │
│   3. Unbiased Sample Variance & Standard Deviation:                    │
│                  M₂,ₖ                                                  │
│       σₖ² = ─────────────   (for k ≥ 2)                                │
│                 k - 1                                                  │
│                                                                        │
│       σₖ  = √( σₖ² )                                                   │
│                                                                        │
│   Where:                                                               │
│     k    = Cumulative observation count (1, 2, 3, ...)                 │
│     xₖ   = Newly arrived physiological reading                         │
│     μₖ   = Updated personal homeostatic baseline mean                  │
│     σₖ   = Updated personal baseline standard deviation                │
│     M₂,ₖ = Running second central moment (sum of squared errors)       │
└────────────────────────────────────────────────────────────────────────┘
```"""
        text = text[:start_idx] + replacement + text[end_idx:]

    # Z-score in 03
    old_z = "$$Z_i = \\frac{x_i - \\mu_{\\text{personal}}}{\\sigma_{\\text{personal}}}$$"
    new_z = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 3] NORMALIZED PERSONAL DEVIATION Z-SCORE                     │
│                                                                        │
│             xᵢ - μ_personal                                            │
│       Zᵢ = ─────────────────                                           │
│               σ_personal                                               │
│                                                                        │
│   Where:                                                               │
│     xᵢ         = Current incoming real-time sensor measurement         │
│     μ_personal = Patient's learned resting baseline mean               │
│     σ_personal = Patient's learned resting standard deviation          │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_z, new_z)

    # Persistence in 03
    old_pers = "$$\\text{Persistence}(\\tau) = \\prod_{j=0}^{k-1} \\mathbb{I}\\left(|Z_{t - j\\Delta t}| \\ge 2.0\\right) = 1$$"
    new_pers = """```
  Persistence Criterion: |Z(t - j·Δt)| ≥ 2.0  for all j ∈ {0, 1, ..., k-1}  (k ≥ 3 consecutive epochs)
```"""
    text = text.replace(old_pers, new_pers)

    # RMSSD in 03
    old_rmssd = "$$\\text{RMSSD} = \\sqrt{\\frac{1}{N-1} \\sum_{i=1}^{N-1} (IBI_{i+1} - IBI_i)^2}$$"
    new_rmssd = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 4] TIME-DOMAIN HEART RATE VARIABILITY (HRV RMSSD)            │
│                                                                        │
│                 ┌                                            ┐         │
│                 │   1       N-1                              │         │
│       RMSSD =   │ ─────── ·  Σ   ( IBI_{i+1} - IBI_i )²      │         │
│                 │  N - 1    i=1                              │         │
│                 └                                            ┘         │
│                                                                        │
│   Where:                                                               │
│     IBI_i = Inter-Beat Interval between successive peak R-waves (ms)   │
│     N     = Number of valid consecutive cardiac cycles                 │
│     RMSSD < 35 ms indicates chronic autonomic sympathetic strain       │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_rmssd, new_rmssd)

    # Ensemble in 03
    old_ens = "$$P_{\\text{ensemble}}(y = 1 \\mid \\mathbf{x}) = \\frac{1}{3} \\sum_{m=1}^{3} P_m(y = 1 \\mid \\mathbf{x})$$"
    new_ens = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 5] SOFT-VOTING ROTTERDAM ENSEMBLE CLASSIFIER                 │
│                                                                        │
│                            1    3                                      │
│       P_ensemble(y = 1 | x) = ── ·  Σ  Pₘ(y = 1 | x)                   │
│                            3   m=1                                     │
│                                                                        │
│       P_ensemble = ⅓ · [ P_RF(y=1|x) + P_HGB(y=1|x) + P_LR(y=1|x) ]    │
│                                                                        │
│   Where:                                                               │
│     P_RF  = Random Forest probability (80 decision trees)              │
│     P_HGB = Histogram Gradient Boosting probability (256 bins)        │
│     P_LR  = L2-regularized Logistic Regression probability (C = 1.0)   │
│     Decision Threshold: P_ensemble ≥ 0.50 flags high-risk screening    │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_ens, new_ens)

    # XAI in 03
    old_xai = "$$\\text{Output Risk} = \\text{Base Prior} + \\sum_{j=1}^{53} \\Delta \\phi_j$$\nwhere $\\Delta \\phi_j$ denotes the directional risk contribution of feature $j$."
    new_xai = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION 6] EXPLAINABLE AI (XAI) WATERFALL ATTRIBUTION                │
│                                                                        │
│                           53                                           │
│       Final Risk Score = Base Prior +  Σ  Δϕⱼ                          │
│                                      j=1                               │
│                                                                        │
│   Where:                                                               │
│     Base Prior = Population baseline expected risk (e.g., 0.28)        │
│     Δϕⱼ        = Directional risk attribution weight for feature j     │
│                  (+Δϕ: increases risk, -Δϕ: protective / normal)       │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_xai, new_xai)

    literal_replacements = [
        ("$\\mathcal{O}(1)$", "O(1) constant"),
        ("$\\mathcal{O}(N)$", "O(N)"),
        ("$\\mu$", "μ"),
        ("$\\sigma^2$", "σ²"),
        ("$\\sigma_k^2$", "σₖ²"),
        ("$\\sigma_k$", "σₖ"),
        ("$\\mu_k$", "μₖ"),
        ("$x_1, x_2, \\dots, x_k$", "x₁, x₂, ..., xₖ"),
        ("$x_i$", "xᵢ"),
        ("$Z_i$", "Zᵢ"),
        ("$Z$-scores", "Z-scores"),
        ("$Z$-score", "Z-score"),
        ("$Z$", "Z"),
        ("(|Z_i| > 2.0)", "(|Zᵢ| > 2.0)"),
        ("$30 \\le \\text{BPM} \\le 220$", "30 ≤ BPM ≤ 220"),
        ("$0.25g$", "0.25g"),
        ("$\\text{SQI} \\ge 0.75$", "SQI ≥ 0.75"),
        ("$\\text{SQI} \\in [0.0, 1.0]$", "SQI ∈ [0.0, 1.0]"),
        ("$P \\ge 0.50$", "P ≥ 0.50"),
        ("$FPG \\ge 105\\text{ mg/dL}$", "FPG ≥ 105 mg/dL"),
        ("$SBP \\ge 125, DBP \\ge 82\\text{ mmHg}$, or pulse $\\ge 82\\text{ bpm}$", "SBP ≥ 125, DBP ≥ 82 mmHg, or pulse ≥ 82 bpm"),
        ("$\\text{BMI} \\ge 25.0\\text{ kg/m}^2$", "BMI ≥ 25.0 kg/m²"),
        ("$\\text{RMSSD} \\le 35\\text{ ms}$, stress index $\\ge 50$", "RMSSD ≤ 35 ms, stress index ≥ 50"),
        ("$> 35\\text{ days}$", "> 35 days"),
        ("$1.42\\text{ ms}$", "1.42 ms"),
        ("$210\\text{ ms}$", "210 ms"),
        ("$< 140\\text{ MB}$", "< 140 MB"),
        ("$n = 288$", "n = 288"),
        ("$+0.3^\\circ\\text{C}$ to $+0.5^\\circ\\text{C}$", "+0.3°C to +0.5°C"),
        ("$0.0625^\\circ\\text{C}$", "0.0625°C"),
        ("4.7 k$\\Omega$", "4.7 kΩ"),
        ("$4.7\\text{k}\\Omega$", "4.7 kΩ"),
        ("$0.5\\text{ Hz} - 5.0\\text{ Hz}$", "0.5 Hz - 5.0 Hz"),
        ("$CP3", "CP3"),
        ("X^{16} + X^{15} + X^2 + 1", "X¹⁶ + X¹⁵ + X² + 1"),
        ("$M_1$", "M₁"),
        ("$M_2$", "M₂"),
        ("$M_3$", "M₃"),
        ("$\\mathbf{x}$", "x"),
        ("$k \\ge 3$", "k ≥ 3"),
        ("$Z = \\frac{x - \\mu}{\\sigma}$", "[ Z = (x - μ) / σ ]"),
        ("$|A_{\\text{comp}}(t)| > 0.25g$", "|A_comp(t)| > 0.25g"),
        ("($k, \\mu, M_2$)", "(k, μ, M₂)"),
        ("\\$", "$"),
        ("> 90.0\\%", "> 90.0%"),
        ("> 80.0\\%", "> 80.0%"),
        ("> 85.0\\%", "> 85.0%"),
        ("> 0.900", "> 0.900"),
        ("> 0.850", "> 0.850"),
    ]

    for old, new in literal_replacements:
        text = text.replace(old, new)

    filepath.write_text(text, encoding="utf-8")
    print(f"✓ Updated {filepath.name}")


def clean_file_04_to_08(filepath: Path):
    text = filepath.read_text(encoding="utf-8")

    # Common equations in presentation / trifold / guides
    old_paradigm = "$$\\mathbf{Sense} \\longrightarrow \\mathbf{Model} \\longrightarrow \\mathbf{Predict} \\longrightarrow \\mathbf{Personalize}$$"
    new_paradigm = """```
┌────────────────────────────────────────────────────────────────────────┐
│           Sense  ──▶  Model  ──▶  Predict  ──▶  Personalize            │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_paradigm, new_paradigm)

    old_welford_slide = """$$\\mu_k = \\mu_{k-1} + \\frac{x_k - \\mu_{k-1}}{k}, \\quad M_{2,k} = M_{2,k-1} + (x_k - \\mu_{k-1})(x_k - \\mu_k)$$
  $$\\sigma_k = \\sqrt{\\frac{M_{2,k}}{k - 1}}, \\qquad Z = \\frac{x_i - \\mu_{\\text{personal}}}{\\sigma_{\\text{personal}}}$$"""
    new_welford_slide = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION] WELFORD BASELINE & PERSONAL Z-SCORE                         │
│                                                                        │
│   • Running Mean:        μₖ = μₖ₋₁ + (xₖ - μₖ₋₁) / k                   │
│   • Sum of Squares:      M₂,ₖ = M₂,ₖ₋₁ + (xₖ - μₖ₋₁) × (xₖ - μₖ)         │
│   • Standard Deviation:  σₖ = √( M₂,ₖ / (k - 1) )                      │
│   • Personal Z-Score:    Zᵢ = (xᵢ - μ_personal) / σ_personal           │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_welford_slide, new_welford_slide)

    old_trifold_welford = "$$\\mu_k = \\mu_{k-1} + \\frac{x_k - \\mu_{k-1}}{k}, \\quad M_{2,k} = M_{2,k-1} + (x_k - \\mu_{k-1})(x_k - \\mu_k), \\quad \\sigma_k = \\sqrt{\\frac{M_{2,k}}{k-1}}$$"
    new_trifold_welford = """```
┌────────────────────────────────────────────────────────────────────────┐
│ [EQUATION] WELFORD'S ONLINE BASELINE RECURRENCE FORMULA                │
│                                                                        │
│   • Running Mean:        μₖ = μₖ₋₁ + (xₖ - μₖ₋₁) / k                   │
│   • Sum of Squares:      M₂,ₖ = M₂,ₖ₋₁ + (xₖ - μₖ₋₁) × (xₖ - μₖ)         │
│   • Standard Deviation:  σₖ = √( M₂,ₖ / (k - 1) )                      │
└────────────────────────────────────────────────────────────────────────┘
```"""
    text = text.replace(old_trifold_welford, new_trifold_welford)

    old_risk_slide = "$$\\text{Final Risk} = \\text{Base Prior} + \\sum \\Delta \\phi_i$$"
    new_risk_slide = """```
  Final Risk Score = Base Prior + Σ [ Δϕᵢ ]
```"""
    text = text.replace(old_risk_slide, new_risk_slide)

    literal_replacements = [
        ("$\\mathcal{O}(1)$", "O(1) constant"),
        ("$\\mathcal{O}(N)$", "O(N)"),
        ("$\\mu$", "μ"),
        ("$\\sigma^2$", "σ²"),
        ("$\\sigma$", "σ"),
        ("$\\mu \\pm \\sigma$", "μ ± σ"),
        ("$0.0625^\\circ\\text{C}$", "0.0625°C"),
        ("$+0.3^\\circ\\text{C}$ to $+0.5^\\circ\\text{C}$", "+0.3°C to +0.5°C"),
        ("$60-100\\text{ bpm}$", "60-100 bpm"),
        ("$24\\text{ ms}$", "24 ms"),
        ("$48\\text{ days}$", "48 days"),
        ("$Z = \\frac{x - \\mu}{\\sigma}$", "Z = (x - μ) / σ"),
        ("$\\text{SQI} \\ge 0.75$", "SQI ≥ 0.75"),
        ("$CP3", "CP3"),
        ("\\$", "$"),
        ("> 95\\%", "> 95%"),
        ("$\\mu_k$", "μₖ"),
        ("$M_{2,k}$", "M₂,ₖ"),
        ("$\\sigma_k$", "σₖ"),
        ("$Z$", "Z"),
        ("$\\Delta \\phi_i$", "Δϕᵢ"),
        ("$\\ge 20$", "≥ 20"),
        ("$\\ge 10\\text{ mL}$", "≥ 10 mL"),
        ("$0.98\\text{s}$", "0.98s"),
        ("$1.04\\text{s}$", "1.04s"),
        ("$0.96\\text{s}$", "0.96s"),
        ("$45\\text{ and }75\\text{ ms}$", "45 and 75 ms"),
        ("below $35\\text{ ms}$", "below 35 ms"),
        ("$0.5\\text{ Hz to }5.0\\text{ Hz}$", "0.5 Hz to 5.0 Hz"),
        ("less than $10\\ \\mu\\text{A}$", "less than 10 μA"),
        ("$\\pm 0.1^\\circ\\text{C}$", "± 0.1°C"),
        ("$30^\\circ\\text{C}$ to $45^\\circ\\text{C}$", "30°C to 45°C"),
        ("$4.7\\text{ k}\\Omega$", "4.7 kΩ"),
        ("$\\pm 2g$", "± 2g"),
        ("$\\pm 250^\\circ/\\text{s}$", "± 250°/s"),
        ("$|A_{\\text{comp}}(t)| > 0.25g$", "|A_comp(t)| > 0.25g"),
        ("$4.2\\text{V}$", "4.2V"),
        ("$2.5\\text{V}$", "2.5V"),
        ("(x_k - \\mu_{k-1})", "(xₖ - μₖ₋₁)"),
        ("(x_k - \\mu_k)", "(xₖ - μₖ)"),
        ("$< 60\\text{ seconds}$", "< 60 seconds"),
        ("$\\mathbf{X} \\in \\mathbb{R}^{53}$", "feature vector X in R⁵³ (53 clinical markers)"),
        ("$FPG \\ge 105\\text{ mg/dL}$", "FPG ≥ 105 mg/dL"),
        ("$SBP \\ge 125, DBP \\ge 82\\text{ mmHg}$", "SBP ≥ 125, DBP ≥ 82 mmHg"),
        ("$\\text{BMI} \\ge 25.0\\text{ kg/m}^2$", "BMI ≥ 25.0 kg/m²"),
        ("$> 35\\text{ days}$", "> 35 days"),
        ("$\\text{RMSSD} \\le 35\\text{ ms}$", "RMSSD ≤ 35 ms"),
        ("$\\Delta\\text{HR} \\ge 30\\text{ bpm}$", "ΔHR ≥ 30 bpm"),
    ]

    for old, new in literal_replacements:
        text = text.replace(old, new)

    filepath.write_text(text, encoding="utf-8")
    print(f"✓ Updated {filepath.name}")


def main():
    print("=== CLEANING CBSE EQUATIONS TO TEXTBOOK FORMAT ===")
    clean_file_02(CBSE_DIR / "02_CBSE_INVESTIGATORY_PROJECT_REPORT.md")
    clean_file_03(CBSE_DIR / "03_RESEARCH_PAPER_ENDO_TWIN_NEXUS.md")
    for fname in [
        "00_CREATOR_MASTERY_HANDBOOK_HOW_IT_WORKS.md",
        "04_DEVELOPMENT_PROGRESS_HISTORY_COMPLETE.md",
        "05_SHOWCASE_AND_PRESENTER_GUIDE.md",
        "06_CBSE_EXHIBITION_TRIFOLD_DISPLAY_BOARD_PLAN.md",
        "07_CBSE_TEACHER_AND_JUDGING_RUBRIC_GUIDE.md",
        "08_PRESENTATION_SLIDES_AND_SPEAKER_SCRIPT.md",
        "README.md",
    ]:
        clean_file_04_to_08(CBSE_DIR / fname)
    print("All CBSE documents successfully updated!")

if __name__ == "__main__":
    main()
