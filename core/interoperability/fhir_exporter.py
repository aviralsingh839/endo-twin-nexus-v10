"""
HL7 FHIR R4 Export & Conversion Module for ENDO-TWIN NEXUS.
Converts internal patient records, bio-signal observations, ultrasound findings,
and screening reports into standard HL7 FHIR R4 JSON resources.
"""

from __future__ import annotations

import datetime
import json
from typing import Any, Dict, List, Optional


class FHIRExporter:
    """Exports ENDO-TWIN physiological twin data to HL7 FHIR R4 format."""

    @staticmethod
    def export_patient(patient_record: Dict[str, Any]) -> Dict[str, Any]:
        """Convert an internal patient record to a FHIR Patient resource."""
        patient_id = patient_record.get("patient_id") or patient_record.get("anonymous_id", "P00000")
        name = patient_record.get("display_name", "Anonymous Patient")
        gender = patient_record.get("gender", "unknown").lower()
        if gender not in ["male", "female", "other", "unknown"]:
            gender = "unknown"

        resource: Dict[str, Any] = {
            "resourceType": "Patient",
            "id": str(patient_id),
            "meta": {
                "profile": ["http://hl7.org/fhir/StructureDefinition/Patient"],
                "lastUpdated": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            },
            "identifier": [
                {
                    "system": "https://endo-twin-nexus.org/patients",
                    "value": str(patient_id),
                }
            ],
            "active": True,
            "name": [
                {
                    "use": "official",
                    "text": name,
                }
            ],
            "gender": gender,
        }

        age = patient_record.get("age_years") or patient_record.get("age")
        if age and isinstance(age, (int, float)):
            approx_birth_year = datetime.datetime.now().year - int(age)
            resource["birthDate"] = f"{approx_birth_year}-01-01"

        return resource

    @staticmethod
    def export_vital_observation(
        patient_id: str,
        code: str,
        display: str,
        value: float,
        unit: str,
        timestamp_iso: Optional[str] = None,
        loinc_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Convert a vital measurement (HR, HRV, GSR, Temp) to a FHIR Observation resource."""
        effective_dt = timestamp_iso or datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        coding = []
        if loinc_code:
            coding.append({
                "system": "http://loinc.org",
                "code": loinc_code,
                "display": display,
            })
        coding.append({
            "system": "https://endo-twin-nexus.org/codes",
            "code": code,
            "display": display,
        })

        return {
            "resourceType": "Observation",
            "status": "final",
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                            "code": "vital-signs",
                            "display": "Vital Signs",
                        }
                    ]
                }
            ],
            "code": {
                "coding": coding,
                "text": display,
            },
            "subject": {
                "reference": f"Patient/{patient_id}",
            },
            "effectiveDateTime": effective_dt,
            "valueQuantity": {
                "value": round(float(value), 3),
                "unit": unit,
                "system": "http://unitsofmeasure.org",
            },
        }

    @staticmethod
    def export_diagnostic_report(
        patient_id: str,
        report_id: str,
        title: str,
        findings_text: str,
        risk_level: str,
        confidence: float,
        model_version: str = "v9.0",
    ) -> Dict[str, Any]:
        """Convert screening/diagnostic report to a FHIR DiagnosticReport resource."""
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        return {
            "resourceType": "DiagnosticReport",
            "id": str(report_id),
            "status": "final",
            "category": [
                {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0074",
                            "code": "END",
                            "display": "Endocrinology",
                        }
                    ]
                }
            ],
            "code": {
                "coding": [
                    {
                        "system": "https://endo-twin-nexus.org/reports",
                        "code": "PCOS_SCREENING",
                        "display": title,
                    }
                ],
                "text": title,
            },
            "subject": {
                "reference": f"Patient/{patient_id}",
            },
            "effectiveDateTime": now_iso,
            "issued": now_iso,
            "conclusion": f"Risk Signal: {risk_level} (Confidence: {round(confidence, 2)}). {findings_text}",
            "extension": [
                {
                    "url": "https://endo-twin-nexus.org/fhir/StructureDefinition/model-version",
                    "valueString": model_version,
                }
            ],
        }

    @classmethod
    def export_patient_bundle(cls, patient_data: Dict[str, Any], measurements: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Export full patient health history as a FHIR Transaction Bundle."""
        patient_resource = cls.export_patient(patient_data)
        patient_id = patient_resource["id"]

        entries = [
            {
                "fullUrl": f"urn:uuid:patient-{patient_id}",
                "resource": patient_resource,
                "request": {
                    "method": "PUT",
                    "url": f"Patient/{patient_id}",
                },
            }
        ]

        loinc_map = {
            "hr": ("8867-4", "Heart rate", "beats/min"),
            "hrv": ("80404-7", "R-R interval variability", "ms"),
            "temp": ("8310-5", "Body temperature", "degC"),
            "gsr": ("custom-gsr", "Galvanic Skin Response", "uS"),
        }

        for i, m in enumerate(measurements):
            m_type = m.get("measurement_type", "vital").lower()
            loinc_code, display, unit = loinc_map.get(m_type, (None, m_type.upper(), "units"))
            val = m.get("value", 0.0)
            obs = cls.export_vital_observation(
                patient_id=patient_id,
                code=m_type,
                display=display,
                value=val,
                unit=unit,
                loinc_code=loinc_code,
            )
            entries.append({
                "fullUrl": f"urn:uuid:obs-{i}",
                "resource": obs,
                "request": {
                    "method": "POST",
                    "url": "Observation",
                },
            })

        return {
            "resourceType": "Bundle",
            "type": "transaction",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "entry": entries,
        }
