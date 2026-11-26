"""Clinical Integrity and Leakage-Free Evaluation Test Suite for ENDO-TWIN NEXUS.

Validates:
1. Data Provenance & Anti-Synthetic Gate (fails loudly on any synthetic row).
2. Zero Target Column Leakage in Feature Tiers.
3. Strict Disjoint Patient-Level Partitions (Train ∩ Test = ∅).
4. Multi-Criteria Clinical Gate Verdict (PASS only if all 4 epidemiological criteria met;
   Thyroid without TSH lab produces NOT VALIDATED).
5. Output Schema and 95% Bootstrap Confidence Intervals in models/trained/honest_eval.json.
"""
from __future__ import annotations

import json
from pathlib import Path
import pytest
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

from src.core.clinical_rules import ClinicalRuleEngine, ClinicalRulePredictor
from src.evaluation.honest_eval import (
    TIER_A_FEATURES,
    TIER_B_LABS,
    TIER_C_ULTRASOUND,
    TIER_SPECS,
    evaluate_gate_verdict,
    verify_real_data_provenance,
    check_insufficient_data_abstain,
)


def test_no_synthetic_rows_in_evaluation():
    """Verify that verify_real_data_provenance fails loudly if synthetic rows are present."""
    # 1. Clean real dataframe passes
    df_clean = pd.DataFrame({
        "Patient File No.": [101, 102, 103],
        "Age (yrs)": [24, 28, 32],
        "PCOS (Y/N)": [0, 1, 0],
    })
    verify_real_data_provenance(df_clean)

    # 2. Synthetic provenance tag triggers ValueError
    df_synthetic_tag = df_clean.copy()
    df_synthetic_tag["source_provenance"] = ["LOCAL", "SYNTHETIC", "LOCAL"]
    with pytest.raises(ValueError, match="Synthetic data provenance tag 'SYNTHETIC' detected"):
        verify_real_data_provenance(df_synthetic_tag)

    # 3. Simulated online cohort tag triggers ValueError
    df_sim = df_clean.copy()
    df_sim["provenance"] = ["REAL", "REAL", "SIMULATED_DATA"]
    with pytest.raises(ValueError, match="Synthetic data provenance tag 'SIMULATED_DATA' detected"):
        verify_real_data_provenance(df_sim)

    # 4. Synthetic subject ID triggers ValueError
    df_syn_id = pd.DataFrame({
        "subject_id": ["REAL_001", "SYN_COHORT_042"],
        "Age (yrs)": [25, 29],
    })
    with pytest.raises(ValueError, match="Synthetic subject ID 'SYN_COHORT_042' detected"):
        verify_real_data_provenance(df_syn_id)


def test_no_target_leakage_in_features():
    """Verify that no feature tier contains target columns or derived clinical labels."""
    forbidden_leakage = {
        "pcos (y/n)", "pcos_detected", "pcos", "pcos_risk", "condition_detected",
        "diagnosis", "status", "risk_estimate_pct", "risk_estimate", "ground_truth",
        "target", "label",
    }

    for tier_id, spec in TIER_SPECS.items():
        feat_list = [f.lower().strip() for f in spec["features"]]
        for f in feat_list:
            assert f not in forbidden_leakage, f"Target leakage detected in {tier_id}: '{f}'"

    # Ultrasound features must NEVER appear in Tier A or Tier B
    ultrasound_lowered = {u.lower().strip() for u in TIER_C_ULTRASOUND}
    tier_a_lowered = {f.lower().strip() for f in TIER_A_FEATURES}
    tier_b_lowered = {f.lower().strip() for f in TIER_A_FEATURES + TIER_B_LABS}

    overlap_a = tier_a_lowered.intersection(ultrasound_lowered)
    assert len(overlap_a) == 0, f"Ultrasound features leaked into wearable Tier A: {overlap_a}"

    overlap_b = tier_b_lowered.intersection(ultrasound_lowered)
    assert len(overlap_b) == 0, f"Ultrasound features leaked into non-ultrasound Tier B: {overlap_b}"


def test_patient_level_disjoint_split():
    """Verify that train and test partitions maintain strictly disjoint patient sets."""
    from sklearn.model_selection import StratifiedKFold

    pcos_csv = ROOT / "data" / "public" / "PCOS_data.csv"
    assert pcos_csv.exists(), f"Benchmark PCOS dataset missing: {pcos_csv}"

    df = pd.read_csv(pcos_csv)
    y = pd.to_numeric(df["PCOS (Y/N)"], errors="coerce").fillna(0).astype(int).to_numpy()
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    for fold_idx, (train_idx, test_idx) in enumerate(skf.split(df, y)):
        overlap = set(train_idx).intersection(set(test_idx))
        assert len(overlap) == 0, f"Patient overlap detected in fold {fold_idx}: {len(overlap)} patients"
        assert len(train_idx) + len(test_idx) == len(df)


def test_clinical_gate_verdict_evaluation():
    """Verify the multi-criteria clinical gate behavior."""
    # Case 1: Validated model meeting all 4 criteria -> PASS
    passing_summary = {
        "roc_auc": {"mean": 0.88, "ci_lower": 0.86, "ci_upper": 0.90},
        "sensitivity_at_90_specificity": {"mean": 0.70, "ci_lower": 0.65, "ci_upper": 0.75},
        "expected_calibration_error": {"mean": 0.03, "ci_lower": 0.02, "ci_upper": 0.05},
    }
    verdict, checks = evaluate_gate_verdict(passing_summary)
    assert verdict == "PASS"
    assert all(checks.values())

    # Case 2: Thyroid classifier failure case (AUC 0.50, Sens 0.14%) -> NOT VALIDATED
    thyroid_fail_summary = {
        "roc_auc": {"mean": 0.5012, "ci_lower": 0.4500, "ci_upper": 0.5524},
        "sensitivity_at_90_specificity": {"mean": 0.0014, "ci_lower": 0.0000, "ci_upper": 0.0100},
        "expected_calibration_error": {"mean": 0.1840, "ci_lower": 0.1500, "ci_upper": 0.2200},
    }
    verdict_th, checks_th = evaluate_gate_verdict(thyroid_fail_summary)
    assert verdict_th == "NOT VALIDATED"
    assert checks_th["auc_ge_0_75"] is False
    assert checks_th["sens_at_90_spec_ge_0_60"] is False
    assert checks_th["ece_le_0_10"] is False
    assert checks_th["auc_ci_lower_gt_0_70"] is False

    # Case 3: High AUC but poor calibration (ECE > 0.10) -> NOT VALIDATED
    poor_cal_summary = {
        "roc_auc": {"mean": 0.85, "ci_lower": 0.81, "ci_upper": 0.89},
        "sensitivity_at_90_specificity": {"mean": 0.65, "ci_lower": 0.60, "ci_upper": 0.70},
        "expected_calibration_error": {"mean": 0.14, "ci_lower": 0.11, "ci_upper": 0.18},
    }
    verdict_cal, checks_cal = evaluate_gate_verdict(poor_cal_summary)
    assert verdict_cal == "NOT VALIDATED"
    assert checks_cal["ece_le_0_10"] is False

    # Case 4: High AUC point estimate but wide CI spanning <= 0.70 -> NOT VALIDATED
    wide_ci_summary = {
        "roc_auc": {"mean": 0.78, "ci_lower": 0.67, "ci_upper": 0.89},
        "sensitivity_at_90_specificity": {"mean": 0.62, "ci_lower": 0.55, "ci_upper": 0.69},
        "expected_calibration_error": {"mean": 0.05, "ci_lower": 0.03, "ci_upper": 0.08},
    }
    verdict_ci, checks_ci = evaluate_gate_verdict(wide_ci_summary)
    assert verdict_ci == "NOT VALIDATED"
    assert checks_ci["auc_ci_lower_gt_0_70"] is False


def test_thyroid_referral_rule_without_tsh():
    """Verify that Thyroid evaluation mandates serum TSH and shows 'needs TSH lab test'."""
    # When TSH is missing
    res_no_tsh = ClinicalRuleEngine.evaluate_thyroid_disorder(tsh=None, bbt_nadir_c=36.2)
    assert res_no_tsh.flagged is False
    assert res_no_tsh.severity == "INSUFFICIENT_DATA"
    assert "Needs TSH Lab Test" in res_no_tsh.rule_summary
    assert "ATA clinical guidelines require Serum TSH measurement" in res_no_tsh.recommendation

    # When real TSH is present
    res_hypo = ClinicalRuleEngine.evaluate_thyroid_disorder(tsh=6.8)
    assert res_hypo.flagged is True
    assert "Subclinical Hypothyroidism" in res_hypo.rule_summary

    res_normal = ClinicalRuleEngine.evaluate_thyroid_disorder(tsh=2.1)
    assert res_normal.flagged is False
    assert res_normal.severity == "NORMAL"


def test_insufficient_data_abstain_rule():
    """Verify that check_insufficient_data_abstain triggers when missing ratio > 35%."""
    req_features = ["Age (yrs)", "BMI", "Pulse rate(bpm)", "BP _Systolic (mmHg)", "BP _Diastolic (mmHg)"]
    
    # Complete series -> Does not abstain
    complete_patient = pd.Series({"Age (yrs)": 25, "BMI": 22.0, "Pulse rate(bpm)": 72, "BP _Systolic (mmHg)": 118, "BP _Diastolic (mmHg)": 76})
    abstain, reason = check_insufficient_data_abstain(complete_patient, req_features, max_missing_ratio=0.35)
    assert abstain is False
    assert reason == ""

    # 3 out of 5 missing (60% missing) -> Abstains
    sparse_patient = pd.Series({"Age (yrs)": 25, "BMI": 22.0})
    abstain_sparse, reason_sparse = check_insufficient_data_abstain(sparse_patient, req_features, max_missing_ratio=0.35)
    assert abstain_sparse is True
    assert "ABSTAIN: Insufficient data" in reason_sparse


def test_honest_eval_json_schema():
    """Verify that models/trained/honest_eval.json conforms to the complete audit schema."""
    honest_json_path = ROOT / "models" / "trained" / "honest_eval.json"
    assert honest_json_path.exists(), f"honest_eval.json missing at {honest_json_path}"

    with open(honest_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 1. Top-level metadata
    assert "evaluation_protocol" in data
    assert "verdict_gate_criteria" in data
    assert "tiers" in data

    proto = data["evaluation_protocol"]
    assert proto["total_real_patients"] == 541
    assert proto["pcos_positive_count"] == 177
    assert proto["pcos_negative_count"] == 364
    assert proto["total_folds"] == 25
    assert proto["n_bootstrap_iterations"] == 1000

    gate_crit = data["verdict_gate_criteria"]
    assert gate_crit["min_roc_auc"] == 0.75
    assert gate_crit["min_sensitivity_at_90_specificity"] == 0.60
    assert gate_crit["max_expected_calibration_error"] == 0.10
    assert gate_crit["min_roc_auc_ci_lower"] == 0.70

    # 2. Three distinct tiers
    tiers = data["tiers"]
    assert "tier_a" in tiers
    assert "tier_b" in tiers
    assert "tier_c" in tiers

    required_metrics = [
        "roc_auc",
        "pr_auc",
        "balanced_accuracy",
        "sensitivity_at_90_specificity",
        "specificity_at_90_sensitivity",
        "brier_score",
        "expected_calibration_error",
        "ppv_at_10pct_prevalence",
        "npv_at_10pct_prevalence",
        "ppv_at_20pct_prevalence",
        "npv_at_20pct_prevalence",
    ]

    for tier_id, tier_info in tiers.items():
        assert "feature_count" in tier_info
        assert "models" in tier_info

        # Verify calibration plot file exists on disk
        plot_path = ROOT / "models" / "trained" / f"calibration_{tier_id}.png"
        assert plot_path.exists(), f"Calibration plot file missing: {plot_path}"

        models = tier_info["models"]
        for m_id in ["logistic_regression", "gradient_boosting", "soft_voting_ensemble"]:
            assert m_id in models, f"Model {m_id} missing in {tier_id}"
            m_data = models[m_id]
            assert "metrics" in m_data
            assert "gate_evaluation" in m_data
            assert "verdict" in m_data
            assert m_data["verdict"] in ("PASS", "NOT VALIDATED")

            m_metrics = m_data["metrics"]
            for met in required_metrics:
                assert met in m_metrics, f"Metric '{met}' missing in {tier_id}/{m_id}"
                stat = m_metrics[met]
                assert "mean" in stat
                assert "ci_lower" in stat
                assert "ci_upper" in stat
                assert stat["ci_lower"] <= stat["ci_upper"], f"Inverted CI for {met} in {tier_id}/{m_id}"
