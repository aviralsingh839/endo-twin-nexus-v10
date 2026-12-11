"""Unit tests for ENDO-TWIN NEXUS V9.0 Upgrades:
- Explainable AI (XAI) Attribution & Visual Waterfall Engine
- Ultrasound Computer Vision Follicle AI & 3D Ovarian Volume
- Longitudinal Ovulation & Cycle Forecasting Engine
- Publication-Grade Multi-Page PDF Clinical Dossier Generator & SHA-256 Seal
- ESP32-S3 BLE GATT Wireless Telemetry Reader
- Interactive Clinical Simulator GUI Widget
"""
import os
import tempfile
from pathlib import Path

# Ensure headless Qt
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest

from PySide6.QtWidgets import QApplication

from src.disease_modules.pcos_ai_inference import BENCHMARK_SUBJECTS, PCOSAIPredictor
from src.disease_modules.xai_explainer import XAIExplainer
from src.disease_modules.ultrasound_cv_ai import UltrasoundFollicleAnalyzer
from src.disease_modules.cycle_forecaster import CycleForecaster
from src.utils.pdf_clinical_dossier import ClinicalDossierPDFGenerator, compute_dossier_hash
from src.serial_io.ble_reader import BLEReader, unpack_nexus_packet, telemetry_to_sensor_sample
from desktop.clinical_simulator_widget import ClinicalSimulatorWidget


@pytest.fixture(scope="session")
def qapp():
    """Ensure QApplication is active for Qt GUI / PDF tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# ==============================================================================
# 1. EXPLAINABLE AI (XAI) ATTRIBUTION TESTS
# ==============================================================================
def test_xai_explainer_severe_pcos():
    """Test XAI attribution on classic severe PCOS test subject."""
    predictor = PCOSAIPredictor()
    explainer = XAIExplainer(predictor)

    subject = BENCHMARK_SUBJECTS["PCOS_Phenotype_A_Severe"]["data"]
    res = explainer.explain(subject)

    assert res.predicted_probability > 0.50
    assert len(res.top_risk_drivers) >= 2
    # Verify top risk drivers have positive attribution
    for driver in res.top_risk_drivers:
        assert driver.attribution_score > 0.0
        assert driver.direction == "risk_driver"

    # Verify ASCII waterfall chart is properly formatted
    assert (
        "EXPLAINABLE AI (SHAP) LOCAL FEATURE ATTRIBUTION WATERFALL" in res.waterfall_ascii_chart
        or "EXPLAINABLE AI (XAI) LOCAL FEATURE ATTRIBUTION WATERFALL" in res.waterfall_ascii_chart
    )
    assert "Final Predicted Probability:" in res.waterfall_ascii_chart

    # Verify dictionary serialization
    d = res.to_dict()
    assert "summary_verdict" in d
    assert "top_risk_drivers" in d
    assert "waterfall_ascii_chart" in d


def test_xai_explainer_healthy_control():
    """Test XAI attribution on healthy normal test subject."""
    predictor = PCOSAIPredictor()
    explainer = XAIExplainer(predictor)

    subject = BENCHMARK_SUBJECTS["Healthy_Control_Normal"]["data"]
    res = explainer.explain(subject)

    assert res.predicted_probability < 0.25
    # Protective factors should be identified
    assert len(res.top_protective_factors) >= 1
    for factor in res.top_protective_factors:
        assert factor.attribution_score < 0.0
        assert factor.direction in ("protective", "protective_factor")


# ==============================================================================
# 2. ULTRASOUND COMPUTER VISION AI TESTS
# ==============================================================================
def test_prolate_ellipsoid_volume():
    """Verify standard prolate ellipsoid volume calculation: V = 0.523 * L * W * H."""
    analyzer = UltrasoundFollicleAnalyzer()
    vol = analyzer.compute_prolate_ellipsoid_volume(3.0, 2.0, 1.5)
    expected = 0.5233 * 3.0 * 2.0 * 1.5
    assert abs(vol - expected) < 1e-3


def test_ultrasound_cv_pcos_detection():
    """Verify automated AFC and PCOM classification on synthetic PCOS ultrasound."""
    analyzer = UltrasoundFollicleAnalyzer()
    img = analyzer.generate_synthetic_ultrasound(is_pcos=True, follicle_count=16, seed=77)
    res = analyzer.analyze_image(img)

    assert res.total_follicles_detected >= 10
    assert res.follicles_2_to_9mm_count >= 8
    assert res.is_pcom is True
    assert "Peripheral Necklace" in res.follicle_distribution_pattern or len(res.pcom_evidence) > 0

    d = res.to_dict()
    assert "total_follicles_detected" in d
    assert "ovary_volume_cm3" in d


def test_ultrasound_cv_healthy_detection():
    """Verify specificity on synthetic physiological control ultrasound."""
    analyzer = UltrasoundFollicleAnalyzer()
    img = analyzer.generate_synthetic_ultrasound(is_pcos=False, follicle_count=4, seed=88)
    res = analyzer.analyze_image(img)

    assert res.total_follicles_detected <= 6
    assert res.ovary_volume_cm3 < 10.0
    assert res.is_pcom is False


# ==============================================================================
# 3. CYCLE & OVULATION FORECASTING TESTS
# ==============================================================================
def test_cycle_forecaster_ovulatory():
    """Verify biphasic thermal shift detection in standard 28-day cycle."""
    forecaster = CycleForecaster(baseline_cycle_length=28)
    temps, hrs = forecaster.generate_synthetic_biometric_series("ovulatory_healthy", n_days=21, seed=42)
    pred = forecaster.forecast_from_timeseries(temps, hrs)

    assert pred.biphasic_shift_detected is True
    assert pred.temperature_shift_celsius > 0.15
    assert pred.estimated_ovulation_day is not None
    assert 11 <= pred.estimated_ovulation_day <= 16
    assert pred.current_phase in ("Early Luteal Phase", "Late Luteal Phase", "Periovulatory Window")
    assert pred.confidence_score >= 0.85


def test_cycle_forecaster_anovulatory():
    """Verify anovulatory cycle detection and oligomenorrhea clinical alerts."""
    forecaster = CycleForecaster(baseline_cycle_length=42)
    temps, hrs = forecaster.generate_synthetic_biometric_series("pcos_anovulatory", n_days=28, seed=42)
    pred = forecaster.forecast_from_timeseries(temps, hrs, patient_history_cycle_length=42)

    assert pred.biphasic_shift_detected is False
    assert any("Oligomenorrhea" in f for f in pred.clinical_flags)


# ==============================================================================
# 4. PUBLICATION-GRADE PDF CLINICAL DOSSIER TESTS
# ==============================================================================
def test_pdf_dossier_generator(qapp):
    """Verify vector PDF compilation and SHA-256 seal integrity."""
    predictor = PCOSAIPredictor()
    generator = ClinicalDossierPDFGenerator()

    subj = BENCHMARK_SUBJECTS["PCOS_Phenotype_A_Severe"]["data"]
    res = predictor.predict(subj)

    patient_meta = {
        "name": "Jane Test Patient",
        "id": "NEX-TEST-001",
        "age": 24,
        "bmi": 28.4,
        "cycle_length": 48,
        "glucose": 116.0,
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        out_pdf = Path(tmpdir) / "test_dossier.pdf"
        gen_path = generator.generate_dossier(patient_meta, res, out_pdf)

        assert gen_path.exists()
        assert gen_path.stat().st_size > 10000  # Non-empty multi-page PDF

        # Verify SHA-256 hash determinism
        seal1 = compute_dossier_hash({"patient": patient_meta, "val": 123})
        seal2 = compute_dossier_hash({"patient": patient_meta, "val": 123})
        assert seal1 == seal2
        assert len(seal1) == 64


# ==============================================================================
# 5. BLE GATT TELEMETRY DECODER TESTS
# ==============================================================================
def test_ble_reader_packet_unpacking():
    """Verify 24-byte binary telemetry decoding conforming to firmware struct."""
    reader = BLEReader(simulate=True)
    raw_pkt = reader.pack_simulated_packet(
        ts_ms=50000,
        ppg=2048,
        gsr=512,
        skin_temp_c=36.75,
        ax=0.05,
        ay=-0.10,
        az=0.98,
        hr=76,
        rr=789,
        flags=0x0001,
    )

    telem = unpack_nexus_packet(raw_pkt)
    assert telem.timestamp_ms == 50000
    assert telem.ppg_raw == 2048
    assert telem.gsr_raw == 512
    assert abs(telem.skin_temp_c - 36.75) < 0.02
    assert telem.heart_rate_bpm == 76
    assert telem.rr_interval_ms == 789

    # Verify conversion to standard SensorSample
    sample = telemetry_to_sensor_sample(telem)
    assert sample.ms == 50000
    assert sample.ir == 2048
    assert sample.source == "ble_gatt"


# ==============================================================================
# 6. CLINICAL SIMULATOR GUI WIDGET TESTS
# ==============================================================================
def test_clinical_simulator_widget_interaction(qapp):
    """Verify ClinicalSimulatorWidget loads presets and executes live recalculations."""
    widget = ClinicalSimulatorWidget(Path("."))

    # Load Severe PCOS preset
    widget._load_preset(0)
    assert widget.age_slider.value() == 24
    assert widget.cb_irregular.isChecked() is True
    assert widget.risk_bar.value() > 50
    assert "POSITIVE" in widget.verdict_title.text()

    # Load Healthy Control preset
    widget._load_preset(4)
    assert widget.cb_irregular.isChecked() is False
    assert widget.risk_bar.value() < 50
    assert "NEGATIVE" in widget.verdict_title.text()
