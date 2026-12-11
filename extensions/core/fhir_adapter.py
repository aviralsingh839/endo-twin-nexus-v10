"""Thin adapter over the existing core.interoperability.FHIRExporter (not modified).

Maps an ExtensionOutput to a FHIR R4 Observation. Abstaining outputs are exported
with an explicit 'indeterminate' interpretation, never as normal.
"""
from __future__ import annotations

from typing import Any

from .contract import ExtensionOutput


def to_fhir_observation(patient_id: str, code: str, display: str, out: ExtensionOutput,
                        unit: str = "1", abstained: bool = False) -> dict[str, Any]:
    from core.interoperability.fhir_exporter import FHIRExporter  # lazy: keep core importable alone

    value = out.value if isinstance(out.value, (int, float)) else float("nan")
    obs = FHIRExporter.export_vital_observation(patient_id=patient_id, code=code, display=display,
                                                value=value, unit=unit)
    obs.setdefault("note", []).append({"text": out.message})
    obs["meta"] = {"tag": [{"code": out.provenance.model_version}, {"code": "research-only"}]}
    if abstained:
        obs["interpretation"] = [{"coding": [{
            "system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation",
            "code": "IND", "display": "Indeterminate"}]}]
    return obs
