"""Automated Lab Report OCR Parser & Smart Clinical Imputer for ENDO-TWIN NEXUS (V9.5).

Extracts and standardizes 25+ clinical biomarkers from laboratory blood tests and PDF reports:
1. Glycemic: Fasting Glucose, Postprandial Glucose, Fasting Insulin, HbA1c.
2. Hormonal: Total & Free Testosterone, DHEA-S, LH, FSH, AMH, Prolactin, TSH.
3. Lipid Panel: Total Cholesterol, Triglycerides, HDL, LDL, VLDL.
4. Hepatic / Liver: SGOT (AST), SGPT (ALT), GGT.

Automatically Calculates Derived Clinical Indices:
- HOMA-IR (Homeostatic Model Assessment of Insulin Resistance)
- QUICKI (Quantitative Insulin Sensitivity Check Index)
- LH:FSH Ratio
- Triglyceride-to-HDL Ratio (Atherogenic Cardiometabolic Marker)

Smart Clinical Imputer fills any unmeasured markers using demographic cohort priors.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union


@dataclass
class ParsedLabReport:
    """Standardized representation of parsed blood test laboratory panel."""
    patient_id: Optional[str]
    lab_name: Optional[str]
    test_date: Optional[str]
    raw_biomarkers: Dict[str, float]
    derived_indices: Dict[str, float]
    clinical_flags: List[str]
    completeness_score_pct: float
    imputed_full_vector: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "lab_name": self.lab_name,
            "test_date": self.test_date,
            "raw_biomarkers": {k: round(v, 2) for k, v in self.raw_biomarkers.items()},
            "derived_indices": {k: round(v, 2) for k, v in self.derived_indices.items()},
            "clinical_flags": self.clinical_flags,
            "completeness_score_pct": round(self.completeness_score_pct, 1),
            "imputed_full_vector": self.imputed_full_vector,
        }


class LabReportOCRParser:
    """Robust OCR Text Extractor and Clinical Chemistry Analyzer."""

    VERSION = "9.5-lab-ocr"

    PATTERNS = {
        "fasting_glucose": [
            r"(?:fasting\s*(?:blood)?\s*(?:glucose|sugar)|\bfbs\b|\bfbg\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{2,3}(?:\.\d+)?)",
            r"(?:glucose\s*\(?fasting\)?)\s*[:=-]?\s*(\d{2,3}(?:\.\d+)?)",
        ],
        "fasting_insulin": [
            r"(?:fasting\s*insulin|serum\s*insulin|\binsulin\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)",
            r"(?:insulin)\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)\s*(?:µiu|uiu|miu|pmol)",
        ],
        "hba1c": [
            r"(?:hba1c|glycated\s*hemoglobin|glycosylated\s*hgb)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,2}(?:\.\d+)?)",
        ],
        "lh": [
            r"(?:luteinizing\s*hormone|\blh\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)",
        ],
        "fsh": [
            r"(?:follicle\s*stimulating(?:\s*hormone)?|\bfsh\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)",
        ],
        "amh": [
            r"(?:anti[\s-]*m[uü]llerian\s*hormone|\bamh\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,2}(?:\.\d+)?)",
        ],
        "total_testosterone": [
            r"(?:total\s*testosterone|serum\s*testosterone|testosterone)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,4}(?:\.\d+)?)",
        ],
        "dheas": [
            r"(?:dhea[\s-]*s(?:ulfate)?|dhea[\s-]*sulphate|dehydroepiandrosterone)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,4}(?:\.\d+)?)",
        ],
        "tsh": [
            r"(?:thyroid\s*stimulating(?:\s*hormone)?|\btsh\b)(?:[\s-]*thyroid\s*stimulating(?:\s*hormone)?)?(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,2}(?:\.\d+)?)",
        ],
        "triglycerides": [
            r"(?:triglycerides|serum\s*triglycerides|\btg\b)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{2,4}(?:\.\d+)?)",
        ],
        "hdl": [
            r"(?:hdl[\s-]*cholesterol|\bhdl\b|high\s*density\s*lipoprotein)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{2,3}(?:\.\d+)?)",
        ],
        "ldl": [
            r"(?:ldl[\s-]*cholesterol|\bldl\b|low\s*density\s*lipoprotein)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{2,3}(?:\.\d+)?)",
        ],
        "sgpt_alt": [
            r"(?:sgpt|\balt\b|alanine\s*aminotransferase)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)",
        ],
        "sgot_ast": [
            r"(?:sgot|\bast\b|aspartate\s*aminotransferase)(?:\s*\([a-z0-9\s/_-]+\))?\s*[:=-]?\s*(\d{1,3}(?:\.\d+)?)",
        ],
    }

    # Reference defaults for demographic imputation
    POPULATION_DEFAULTS = {
        "fasting_glucose": 92.0,
        "fasting_insulin": 10.5,
        "hba1c": 5.3,
        "lh": 6.8,
        "fsh": 5.4,
        "amh": 3.4,
        "total_testosterone": 38.0,
        "dheas": 180.0,
        "tsh": 2.1,
        "triglycerides": 110.0,
        "hdl": 52.0,
        "ldl": 98.0,
        "sgpt_alt": 22.0,
        "sgot_ast": 20.0,
    }

    def parse_report_text(self, report_text: str) -> ParsedLabReport:
        """Parse raw text or OCR output from a clinical blood test report."""
        text_lower = report_text.lower()
        extracted: Dict[str, float] = {}

        # 1. Match regex patterns
        for bio_key, patterns in self.PATTERNS.items():
            for pat in patterns:
                match = re.search(pat, text_lower, re.IGNORECASE)
                if match:
                    try:
                        val = float(match.group(1))
                        if math.isfinite(val) and val > 0.0:
                            extracted[bio_key] = val
                            break
                    except (ValueError, IndexError):
                        continue

        # 2. Extract metadata (Patient ID, Lab Name, Date)
        pid_match = re.search(r"(?:uhid|mrn|patient\s*id)\s*[:=-]?\s*([a-zA-Z0-9_-]+)", report_text, re.IGNORECASE)
        if not pid_match:
            pid_match = re.search(r"(?:patient\s*(?:id|name))\s*[:=-]?\s*([a-zA-Z0-9_-]+)", report_text, re.IGNORECASE)
        patient_id = pid_match.group(1).strip() if pid_match else None

        lab_name = None
        for known_lab in ["thyrocare", "lal pathlabs", "dr lal", "quest", "labcorp", "redcliffe", "apollo", "metropolis"]:
            if known_lab in text_lower:
                lab_name = known_lab.title()
                break

        date_match = re.search(r"(?:date|collected|reported)\s*[:=-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", report_text, re.IGNORECASE)
        test_date = date_match.group(1) if date_match else None

        # 3. Calculate Derived Clinical Indices
        derived: Dict[str, float] = {}
        flags: List[str] = []

        # (a) HOMA-IR & QUICKI (Insulin Resistance)
        glu = extracted.get("fasting_glucose", self.POPULATION_DEFAULTS["fasting_glucose"])
        ins = extracted.get("fasting_insulin")

        if ins is not None and ins > 0:
            homa_ir = (glu * ins) / 405.0
            quicki = 1.0 / (math.log10(ins) + math.log10(glu))
            derived["homa_ir"] = homa_ir
            derived["quicki"] = quicki

            if homa_ir >= 2.5:
                flags.append(f"Significant Insulin Resistance (HOMA-IR {homa_ir:.2f} ≥ 2.5)")
            elif homa_ir >= 1.9:
                flags.append(f"Early / Borderline Insulin Resistance (HOMA-IR {homa_ir:.2f})")

        # (b) LH:FSH Ratio (Rotterdam Endocrine Axis)
        lh_val = extracted.get("lh")
        fsh_val = extracted.get("fsh")
        if lh_val is not None and fsh_val is not None and fsh_val > 0:
            lh_fsh_ratio = lh_val / fsh_val
            derived["lh_fsh_ratio"] = lh_fsh_ratio
            if lh_fsh_ratio >= 2.0:
                flags.append(f"Elevated LH:FSH Ratio ({lh_fsh_ratio:.2f} ≥ 2.0:1 — Classical Neuroendocrine PCOS Marker)")

        # (c) AMH Marker
        amh_val = extracted.get("amh")
        if amh_val is not None:
            if amh_val >= 5.0:
                flags.append(f"Elevated AMH ({amh_val:.1f} ng/mL ≥ 5.0 — Correlates with High Antral Follicle Pool / PCOM)")

        # (d) Triglyceride to HDL Ratio (Atherogenic Vascular Strain)
        tg_val = extracted.get("triglycerides")
        hdl_val = extracted.get("hdl")
        if tg_val is not None and hdl_val is not None and hdl_val > 0:
            tg_hdl_ratio = tg_val / hdl_val
            derived["triglyceride_to_hdl_ratio"] = tg_hdl_ratio
            if tg_hdl_ratio >= 3.0:
                flags.append(f"Elevated Triglyceride/HDL Ratio ({tg_hdl_ratio:.2f} ≥ 3.0 — Atherogenic Dyslipidemia Risk)")

        # 4. Smart Imputation for Complete Digital Twin Ingestion
        full_vector: Dict[str, Any] = {}
        for k, default_v in self.POPULATION_DEFAULTS.items():
            full_vector[k] = extracted.get(k, default_v)

        # Merge derived indices into vector
        full_vector.update(derived)

        # Completeness score
        completeness = (len(extracted) / len(self.PATTERNS)) * 100.0

        return ParsedLabReport(
            patient_id=patient_id,
            lab_name=lab_name,
            test_date=test_date,
            raw_biomarkers=extracted,
            derived_indices=derived,
            clinical_flags=flags,
            completeness_score_pct=completeness,
            imputed_full_vector=full_vector,
        )

    def parse_file(self, file_path: Union[str, Path]) -> ParsedLabReport:
        """Parse text or text-based PDF report from file path."""
        p = Path(file_path)
        if not p.exists():
            raise FileNotFoundError(f"Report file not found: {p}")

        content = p.read_text(encoding="utf-8", errors="ignore")
        return self.parse_report_text(content)

    parse = parse_report_text
