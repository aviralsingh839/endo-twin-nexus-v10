"""ENDO-TWIN NEXUS — Multi-Disease Branch Definitions & Clinical Specifications (V9.5).

Defines the 5 clinical disease branches:
1. PCOS & Reproductive-Endocrine (Rotterdam consensus, HPO axis ODE, follicular arrest)
2. Endometriosis & Adenomyosis (Pelvic pain heatmap, inflammatory flare, rASRM staging)
3. Type 2 Diabetes & Cardiometabolic (Continuous glycemic TIR, eA1c, HOMA-IR/QUICKI)
4. POTS & Autonomic Dysregulation (NASA active standing test, orthostatic HR delta, baroreflex)
5. Thyroid Disorders & Basal Metabolism (Morning BBT nadir, TSH/FT3/FT4 kinetics, RMR)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DiseaseBranchType(str, Enum):
    PCOS = "pcos"
    ENDOMETRIOSIS = "endometriosis"
    DIABETES = "diabetes"
    AUTONOMIC_POTS = "autonomic_pots"
    THYROID = "thyroid"


@dataclass
class DiseaseBranchMeta:
    """Clinical metadata, color schemes, and calculation specifications for a disease branch."""
    branch_id: DiseaseBranchType
    display_name: str
    tagline: str
    icon: str
    primary_color: str
    secondary_color: str
    accent_color: str
    card_bg: str
    badge_bg: str
    clinical_domains: List[str]
    target_biometrics: List[str]
    key_calculations: List[str]
    default_profile: Dict[str, Any]
    evidence_tier: str = "Guideline-Anchored Clinical Decision Rule"

    @property
    def clinical_domain(self) -> str:
        return ", ".join(self.clinical_domains)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id.value,
            "display_name": self.display_name,
            "tagline": self.tagline,
            "icon": self.icon,
            "primary_color": self.primary_color,
            "secondary_color": self.secondary_color,
            "accent_color": self.accent_color,
            "clinical_domains": self.clinical_domains,
            "target_biometrics": self.target_biometrics,
            "key_calculations": self.key_calculations,
            "default_profile": self.default_profile,
            "evidence_tier": self.evidence_tier,
        }


DISEASE_BRANCHES: Dict[DiseaseBranchType, DiseaseBranchMeta] = {
    DiseaseBranchType.PCOS: DiseaseBranchMeta(
        branch_id=DiseaseBranchType.PCOS,
        display_name="PCOS & Reproductive-Endocrine",
        tagline="Rotterdam multi-domain consensus, HPO axis kinetics, and ovulatory trajectory forecasting.",
        icon="🌸",
        primary_color="#ec4899",
        secondary_color="#f43f5e",
        accent_color="#fb7185",
        card_bg="#170c1e",
        badge_bg="#ec489922",
        clinical_domains=[
            "Ovulatory & Menstrual Irregularity",
            "Biochemical & Clinical Hyperandrogenism",
            "Polycystic Ovarian Morphology (PCOM)",
            "Insulin Resistance & Metabolic Risk",
            "Neuroendocrine HPO Axis Pulsatility",
        ],
        target_biometrics=["Basal Body Temperature", "HRV RMSSD", "GSR Tonic", "Resting HR", "Antral Follicles"],
        key_calculations=["Rotterdam Criteria Score", "LH:FSH Surge Ratio", "30-Day HPO ODE Kinetics", "Weibull Menses Survival"],
        default_profile={
            "disease_branch": "pcos",
            "age_years": 26.0,
            "bmi": 24.8,
            "usual_cycle_length_days": 35.0,
            "cycle_irregular": True,
            "glucose_mg_dl": 96.0,
            "fasting_insulin_uIU_ml": 14.5,
            "resting_hr_bpm": 74.0,
            "lh_miu_ml": 12.8,
            "fsh_miu_ml": 5.2,
            "total_testosterone_ng_dl": 62.0,
            "follicle_count": 14,
            "acne_present": True,
            "hirsutism_present": True,
        },
        evidence_tier="Validated ML Model (N=541, 5x5 CV, Tier A AUC 0.884, Tier C AUC 0.957) + Rotterdam Criteria",
    ),
    DiseaseBranchType.ENDOMETRIOSIS: DiseaseBranchMeta(
        branch_id=DiseaseBranchType.ENDOMETRIOSIS,
        display_name="Endometriosis & Adenomyosis",
        tagline="Guideline-anchored clinical decision rule: rASRM/ESHRE staging, pelvic pain mapping, and flare tracking.",
        icon="🩸",
        primary_color="#e11d48",
        secondary_color="#be123c",
        accent_color="#c084fc",
        card_bg="#1b0a14",
        badge_bg="#e11d4822",
        clinical_domains=[
            "Peritoneal & Ovarian Lesion Staging (rASRM / #Enzian)",
            "Cyclic & Acyclic Pelvic Pain Severity (VAS)",
            "Systemic Inflammatory Thermal Excursions",
            "Pelvic Autonomic & Myometrial Spasm Dynamics",
            "Post-Surgical / Hormonal Remission Horizon",
        ],
        target_biometrics=["Nocturnal Skin Temp Flares", "GSR Phasic Spikes", "HRV RMSSD Recovery", "Pain VAS Score"],
        key_calculations=["Inflammatory Flare Hazard Index", "rASRM Staging Score (I-IV)", "Menstrual-Peritoneal Flare Timeline", "Dysmenorrhea VAS Score"],
        default_profile={
            "disease_branch": "endometriosis",
            "age_years": 28.0,
            "bmi": 22.4,
            "usual_cycle_length_days": 28.0,
            "cycle_irregular": False,
            "pelvic_pain_vas": 7.5,
            "dysmenorrhea_vas": 8.0,
            "dyspareunia_vas": 5.5,
            "lesion_stage": "Stage III (Moderate)",
            "ca125_u_ml": 48.0,
            "resting_hr_bpm": 76.0,
            "skin_temp_c": 35.8,
            "flare_frequency_per_month": 4.5,
            "on_hormonal_suppression": False,
        },
        evidence_tier="Guideline-Anchored Clinical Decision Rule (rASRM / ESHRE)",
    ),
    DiseaseBranchType.DIABETES: DiseaseBranchMeta(
        branch_id=DiseaseBranchType.DIABETES,
        display_name="Type 2 Diabetes & Cardiometabolic",
        tagline="Guideline-anchored clinical decision rule (ADA 2024 / NCEP-ATP III): glycemic TIR, CV%, eA1c, and HOMA-IR.",
        icon="💧",
        primary_color="#10b981",
        secondary_color="#059669",
        accent_color="#06b6d4",
        card_bg="#081816",
        badge_bg="#10b98122",
        clinical_domains=[
            "Continuous Glycemic Time-In-Range (70-140 mg/dL)",
            "Glycemic Variability Index (CV% <= 36%)",
            "Estimated Glycated Hemoglobin (eA1c)",
            "Homeostatic Insulin Resistance (HOMA-IR / QUICKI)",
            "Hepatic MASLD Burden & Atherogenic Lipid Ratios",
        ],
        target_biometrics=["Continuous Interstitial Glucose", "Resting HR", "Physical Steps", "Sleep Duration", "Blood Pressure"],
        key_calculations=["Time-In-Range (TIR %)", "Glycemic Coefficient of Variation (CV %)", "Estimated HbA1c (eA1c %)", "HOMA-IR & QUICKI", "TG/HDL Atherogenic Ratio"],
        default_profile={
            "disease_branch": "diabetes",
            "age_years": 38.0,
            "bmi": 29.5,
            "glucose_mg_dl": 134.0,
            "postprandial_glucose_mg_dl": 182.0,
            "fasting_insulin_uIU_ml": 22.0,
            "hba1c_pct": 7.1,
            "triglycerides_mg_dl": 195.0,
            "hdl_mg_dl": 38.0,
            "systolic_bp": 132.0,
            "diastolic_bp": 84.0,
            "resting_hr_bpm": 78.0,
            "step_count": 4200,
            "daily_carb_grams": 220.0,
        },
        evidence_tier="Guideline-Anchored Clinical Decision Rule (ADA 2024 / AHA / NCEP-ATP III)",
    ),
    DiseaseBranchType.AUTONOMIC_POTS: DiseaseBranchMeta(
        branch_id=DiseaseBranchType.AUTONOMIC_POTS,
        display_name="POTS & Autonomic Dysregulation",
        tagline="Guideline-anchored clinical decision rule (ESC/HRS & NASA 10-Min Active Standing): orthostatic HR delta & vagal recovery.",
        icon="⚡",
        primary_color="#0284c7",
        secondary_color="#38bdf8",
        accent_color="#6366f1",
        card_bg="#081422",
        badge_bg="#0284c722",
        clinical_domains=[
            "Postural Orthostatic Tachycardia Delta (Delta HR >= 30 bpm)",
            "Parasympathetic Vagal Recovery (HRV RMSSD)",
            "Sympathetic Hyperarousal (Electrodermal GSR Spikes)",
            "Baroreflex Sensitivity & Chronotropic Incompetence",
            "Orthostatic Fluid & Sodium Hydration Adherence",
        ],
        target_biometrics=["Continuous Heart Rate", "HRV RMSSD", "Electrodermal Tonic GSR", "IMU Posture / Pitch", "SpO2"],
        key_calculations=["Orthostatic Delta HR (Stand - Supine)", "Active Standing 10-Min Test Curve", "Baroreflex Sensitivity Index", "Autonomic Recovery Velocity"],
        default_profile={
            "disease_branch": "autonomic_pots",
            "age_years": 24.0,
            "bmi": 20.8,
            "supine_hr_bpm": 68.0,
            "standing_hr_bpm": 108.0,
            "orthostatic_delta_hr": 40.0,
            "orthostatic_hypotension_present": False,
            "hrv_rmssd_ms": 26.0,
            "gsr_tonic_us": 0.65,
            "daily_sodium_grams": 4.5,
            "daily_fluid_liters": 2.2,
            "brain_fog_vas": 6.0,
            "presyncope_episodes_weekly": 3,
        },
        evidence_tier="Guideline-Anchored Clinical Decision Rule (ESC/HRS & NASA 10-Min Active Standing)",
    ),
    DiseaseBranchType.THYROID: DiseaseBranchMeta(
        branch_id=DiseaseBranchType.THYROID,
        display_name="Thyroid & Basal Metabolism",
        tagline="Guideline-anchored clinical decision rule (ATA): requires serum TSH lab; tracks BBT nadir & FT3/FT4 ratios.",
        icon="🦋",
        primary_color="#f59e0b",
        secondary_color="#fbbf24",
        accent_color="#8b5cf6",
        card_bg="#191307",
        badge_bg="#f59e0b22",
        clinical_domains=[
            "Morning Basal Body Temperature (BBT) Nadir",
            "TSH & Free T3 / Free T4 Conversion Efficiency",
            "Estimated Resting Metabolic Rate (RMR)",
            "Levothyroxine Fasting Absorption Chronopharmacology",
            "Peripheral Cold Intolerance & Autonomic Fatigue",
        ],
        target_biometrics=["Basal Body Temperature", "Resting Heart Rate", "Skin Temp Nadir", "Sleep Quality Score"],
        key_calculations=["BBT Thermal Nadir Shift", "Free T3 : Free T4 Ratio", "Resting Metabolic Rate (kcal/day)", "Thyroid Axis Stability Index"],
        default_profile={
            "disease_branch": "thyroid",
            "age_years": 32.0,
            "bmi": 25.2,
            "tsh_uIU_ml": 4.85,
            "free_t4_ng_dl": 0.92,
            "free_t3_pg_ml": 2.40,
            "morning_bbt_c": 35.9,
            "resting_hr_bpm": 62.0,
            "cold_intolerance_vas": 7.0,
            "fatigue_vas": 6.5,
            "levothyroxine_dose_mcg": 75.0,
            "medication_taken_fasting": True,
        },
        evidence_tier="Guideline-Anchored Clinical Decision Rule (ATA — Requires Serum TSH Lab)",
    ),
}


def get_branch_meta(branch: DiseaseBranchType | str) -> DiseaseBranchMeta:
    """Retrieve metadata for a disease branch."""
    if isinstance(branch, str):
        try:
            b_type = DiseaseBranchType(branch.lower())
        except ValueError:
            b_type = DiseaseBranchType.PCOS
    else:
        b_type = branch
    return DISEASE_BRANCHES.get(b_type, DISEASE_BRANCHES[DiseaseBranchType.PCOS])


BRANCH_METADATA_REGISTRY: Dict[str, DiseaseBranchMeta] = {
    b.value: meta for b, meta in DISEASE_BRANCHES.items()
}
BRANCH_METADATA_REGISTRY.update({b: meta for b, meta in DISEASE_BRANCHES.items()})

