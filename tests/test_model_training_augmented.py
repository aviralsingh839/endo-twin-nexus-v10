"""Tests for Augmented Model Training Pipeline with Online Datasets and Folder Reports."""
from __future__ import annotations

import json
from pathlib import Path
import pytest
import pandas as pd

from desktop.model_trainer_widget import ModelTrainingEngine
from src.disease_modules.pcos_ai_inference import BENCHMARK_SUBJECTS, PCOSAIPredictor
from src.utils.online_data_fetcher import OnlineDataFetcher
from src.utils.report_parser import ClinicalReportParser

ROOT = Path(__file__).resolve().parents[1]


def test_clinical_report_parser_discovery():
    """Verify that ClinicalReportParser discovers all reports in folder and data/reports/."""
    parser = ClinicalReportParser(root_dir=ROOT)
    reports = parser.discover_report_files()
    assert len(reports) >= 4, f"Expected at least 4 reports, found {len(reports)}"
    report_names = [p.name for p in reports]
    assert "Doctor_Analysis_Sample_01.txt" in report_names
    assert "Doctor_Analysis_Sample_03.txt" in report_names
    assert "Patient_Report_Sample_02.txt" in report_names
    assert "Patient_Report_Sample_04.txt" in report_names


def _get_report_path(filename: str) -> Path:
    rep_dir = ROOT / "data" / "reports" / filename
    if rep_dir.exists():
        return rep_dir
    return ROOT / filename


def test_clinical_report_parser_values():
    """Verify exact clinical values extracted from Doctor_Analysis_Sample_01.txt."""
    parser = ClinicalReportParser(root_dir=ROOT)
    report_path = _get_report_path("Doctor_Analysis_Sample_01.txt")
    rec = parser.parse_report_file(report_path)
    assert rec is not None
    assert rec["patient_name"] == "Sample Patient 01"
    assert rec["Pulse rate(bpm)"] == 83.0
    assert rec["hrv_rmssd_ms"] == 35.0
    assert rec["skin_temp_c"] == 32.4
    assert rec["gsr_tonic"] == 418.0
    assert rec["Follicle No. (L)"] == 12
    assert rec["Follicle No. (R)"] == 12
    assert rec["Avg. F size (L) (mm)"] == 8.2
    assert rec["PCOS (Y/N)"] == 0  # 16% risk -> negative screening class


def test_clinical_report_parser_elevated():
    """Verify Patient_Report_Sample_02.txt is classified as PCOS positive (72% risk)."""
    parser = ClinicalReportParser(root_dir=ROOT)
    report_path = _get_report_path("Patient_Report_Sample_02.txt")
    rec = parser.parse_report_file(report_path)
    assert rec is not None
    assert rec["patient_name"] == "Sample Patient 02"
    assert rec["Pulse rate(bpm)"] == 120.0
    assert rec["PCOS (Y/N)"] == 1  # 72% risk -> positive screening class


def test_online_data_fetcher_cached_datasets():
    """Verify OnlineDataFetcher can load cached datasets without errors."""
    fetcher = OnlineDataFetcher(cache_dir=ROOT / "data" / "online")
    df_online = fetcher.load_and_harmonize_online_data(sample_multiethnic=50)
    assert not df_online.empty
    assert len(df_online) >= 50
    assert "PCOS (Y/N)" in df_online.columns or "pcos_detected" in df_online.columns


def test_engine_load_from_reports():
    """Verify ModelTrainingEngine.load_from_reports loads folder reports."""
    engine = ModelTrainingEngine(root_dir=ROOT)
    ok, msg, count = engine.load_from_reports()
    assert ok, f"load_from_reports failed: {msg}"
    assert count >= 4


def test_engine_load_augmented_corpus():
    """Verify ModelTrainingEngine.load_augmented_corpus merges local, online, and reports."""
    engine = ModelTrainingEngine(root_dir=ROOT)
    ok, msg, count = engine.load_augmented_corpus(
        use_local=True,
        use_online=True,
        use_reports=True,
        sample_multiethnic=50,
    )
    assert ok, f"load_augmented_corpus failed: {msg}"
    assert count > 541  # more than base 541 records


def test_production_model_artifact_concordance():
    """Verify that current trained production ensemble achieves 100% benchmark concordance."""
    model_path = ROOT / "models" / "trained" / "pcos_ensemble_v9.joblib"
    manifest_path = ROOT / "models" / "trained" / "model_manifest.json"

    assert model_path.exists(), "Trained model joblib artifact missing"
    assert manifest_path.exists(), "Model manifest JSON missing"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["detection_performance"]["verdict"] in ("PASS", "ACCURATE")
    assert manifest["detection_performance"]["accuracy"] >= 0.88
    assert manifest["complication_performance"]["verdict"] in ("ACCURATE", "PASS", "RULE_BASED_CLINICAL_GUIDELINES")

    predictor = PCOSAIPredictor(model_file=model_path)
    for case_id, case_info in BENCHMARK_SUBJECTS.items():
        inp = predictor.normalize_input(case_info["data"])
        prob = float(predictor.detection_pipeline.predict_proba(inp)[0, 1])
        has_pcod = prob >= 0.50
        exp_pcod = case_info["expected"]["has_pcod"]
        assert has_pcod == exp_pcod, f"Mismatch on {case_id}: predicted {has_pcod}, expected {exp_pcod}"
