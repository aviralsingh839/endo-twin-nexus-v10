"""Tests for HL7 FHIR R4 Exporter."""

from core.interoperability.fhir_exporter import FHIRExporter


def test_fhir_patient_export():
    patient_data = {
        "patient_id": "DEMO-100",
        "display_name": "Test Subject",
        "gender": "female",
        "age_years": 26,
    }
    fhir_patient = FHIRExporter.export_patient(patient_data)
    assert fhir_patient["resourceType"] == "Patient"
    assert fhir_patient["id"] == "DEMO-100"
    assert fhir_patient["gender"] == "female"
    assert fhir_patient["name"][0]["text"] == "Test Subject"


def test_fhir_observation_export():
    obs = FHIRExporter.export_vital_observation(
        patient_id="DEMO-100",
        code="hr",
        display="Heart rate",
        value=72.5,
        unit="beats/min",
        loinc_code="8867-4",
    )
    assert obs["resourceType"] == "Observation"
    assert obs["subject"]["reference"] == "Patient/DEMO-100"
    assert obs["valueQuantity"]["value"] == 72.5
    assert obs["valueQuantity"]["unit"] == "beats/min"


def test_fhir_bundle_export():
    patient_data = {"patient_id": "DEMO-100", "display_name": "Test Subject"}
    measurements = [
        {"measurement_type": "hr", "value": 74.0},
        {"measurement_type": "hrv", "value": 42.0},
    ]
    bundle = FHIRExporter.export_patient_bundle(patient_data, measurements)
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "transaction"
    assert len(bundle["entry"]) == 3  # Patient + 2 Observations
