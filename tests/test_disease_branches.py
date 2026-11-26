"""Comprehensive Verification Suite for Multi-Disease Digital Twin Branches (V9.5).

Tests:
1. Registry & Metadata integrity for all 5 branches.
2. Strict Data Isolation Store (Zero cross-branch contamination or bleed).
3. Accurate Mathematical Formulations & Biological Validity for:
   - PCOS & Reproductive Endocrine Engine
   - Endometriosis & Adenomyosis Engine
   - Type 2 Diabetes & Cardiometabolic Engine
   - POTS & Autonomic Dysregulation Engine
   - Thyroid Disorders & Basal Metabolism Engine
4. Self-Learning Personal Digital Twin Bayesian updating.
5. Dynamic Patient & Doctor Workstation Multi-Branch UI integration.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path
import pytest

from PySide6.QtWidgets import QApplication, QMessageBox

from src.disease_branches.branch_definitions import (
    DiseaseBranchType, DiseaseBranchMeta, get_branch_meta, BRANCH_METADATA_REGISTRY
)
from src.disease_branches.isolated_branch_store import IsolatedBranchStore
from src.disease_branches.branch_self_learning_twin import BranchSelfLearningTwin
from src.disease_branches.pcos_engine import PCOSEngine, PCOSAssessmentResult
from src.disease_branches.endometriosis_engine import EndometriosisEngine, EndometriosisAssessmentResult
from src.disease_branches.diabetes_engine import DiabetesEngine, DiabetesAssessmentResult
from src.disease_branches.autonomic_pots_engine import AutonomicPOTSEngine, POTSAssessmentResult
from src.disease_branches.thyroid_engine import ThyroidEngine, ThyroidAssessmentResult
from desktop.patient_app.disease_branch_views import (
    PCOSBranchView, EndometriosisBranchView, DiabetesBranchView, POTSBranchView, ThyroidBranchView, create_branch_view
)
from desktop.workstation_runtime import ModeConfig
from desktop.patient_app.main import PatientWindow
from desktop.doctor_app.main_enhanced import DoctorWindow


@pytest.fixture(scope="session")
def qapp():
    """Ensure a single QApplication exists for the entire test session."""
    app = QApplication.instance()
    if app is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        app = QApplication([])
    # Mock modal dialogs to avoid hanging headless test runs
    QMessageBox.information = lambda *a, **k: None
    QMessageBox.warning = lambda *a, **k: None
    QMessageBox.critical = lambda *a, **k: None
    return app


@pytest.fixture
def temp_branch_store():
    """Creates a temporary isolated branch store for zero-bleed validation."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="test_branches_"))
    store = IsolatedBranchStore(base_dir=tmp_dir)
    yield store
    shutil.rmtree(tmp_dir, ignore_errors=True)


# =====================================================================
# 1. METADATA & REGISTRY TESTS
# =====================================================================

def test_branch_metadata_registry_completeness():
    """Verify all 5 defined branches exist with non-empty attributes."""
    expected_branches = {
        DiseaseBranchType.PCOS.value,
        DiseaseBranchType.ENDOMETRIOSIS.value,
        DiseaseBranchType.DIABETES.value,
        DiseaseBranchType.AUTONOMIC_POTS.value,
        DiseaseBranchType.THYROID.value,
    }
    registered_keys = set(BRANCH_METADATA_REGISTRY.keys())
    assert expected_branches.issubset(registered_keys)

    for b_type in DiseaseBranchType:
        meta = get_branch_meta(b_type)
        assert meta.branch_id == b_type or meta.branch_id == b_type.value
        assert meta.display_name
        assert meta.icon
        assert meta.primary_color.startswith("#")
        assert len(meta.target_biometrics) > 0
        assert meta.clinical_domain
        assert isinstance(meta.default_profile, dict)


# =====================================================================
# 2. STRICT DATA ISOLATION TESTS (ZERO CROSS-CONTAMINATION)
# =====================================================================

def test_strict_data_isolation_between_branches(temp_branch_store):
    """Ensure data saved to one branch never bleeds into another branch."""
    store = temp_branch_store

    # 1. Save profile in Endometriosis branch
    endo_p = {"name": "Endo Patient A", "pelvic_pain_vas": 8.5, "rasrm_stage": "Stage III"}
    store.save_profile("endometriosis", "PT-ENDO-01", endo_p)

    # 2. Save profile in Diabetes branch
    diab_p = {"name": "Diab Patient B", "fasting_glucose_mg_dl": 145, "hba1c_pct": 7.4}
    store.save_profile("diabetes", "PT-DIAB-01", diab_p)

    # Verify lists
    endo_patients = store.list_patients("endometriosis")
    diab_patients = store.list_patients("diabetes")
    pcos_patients = store.list_patients("pcos")

    assert "PT-ENDO-01" in endo_patients
    assert "PT-ENDO-01" not in diab_patients
    assert "PT-ENDO-01" not in pcos_patients

    assert "PT-DIAB-01" in diab_patients
    assert "PT-DIAB-01" not in endo_patients
    assert "PT-DIAB-01" not in pcos_patients

    # Verify loaded contents
    loaded_endo = store.load_profile("endometriosis", "PT-ENDO-01")
    assert loaded_endo["name"] == "Endo Patient A"
    assert loaded_endo["pelvic_pain_vas"] == 8.5

    # Cross-branch retrieval
    cross = store.get_all_patients_cross_branch()
    assert len(cross) >= 2
    b_ids = {p["branch_id"] for p in cross}
    assert "endometriosis" in b_ids
    assert "diabetes" in b_ids


# =====================================================================
# 3. ACCURATE MATHEMATICAL & CLINICAL ENGINE TESTS
# =====================================================================

def test_pcos_engine_calculations():
    """Verify PCOS Rotterdam criteria, LH:FSH surge, daily WHOOP/Ultrahuman metrics, and dossier export."""
    engine = PCOSEngine()
    profile = {
        "cycle_irregular": True,
        "usual_cycle_length_days": 42,
        "serum_testosterone_ng_dl": 85.0,  # Hyperandrogenism
        "ultrasound_follicle_count": 24,   # PCOM
        "lh_mIU_ml": 18.0,
        "fsh_mIU_ml": 6.0,                 # 3:1 ratio
    }
    telemetry = {
        "hrv": 52.0,
        "heart_rate": 64.0,
        "temperature": 36.4,
    }
    res = engine.evaluate(profile=profile, telemetry=telemetry)
    assert isinstance(res, PCOSAssessmentResult)
    assert res.rotterdam_criteria_met == 3  # All 3 met
    assert pytest.approx(res.lh_fsh_ratio, 0.05) == 3.0
    assert res.probability_pct >= 85.0
    assert res.ovulation_detected is False
    assert res.expected_next_menses_day >= 30.0

    # Daily WHOOP/Ultrahuman metrics
    assert 0.0 <= res.hormonal_recovery_pct <= 100.0
    assert "Recovery" in res.recovery_status or "Resilience" in res.recovery_status
    assert 0.0 <= res.daily_strain_target <= 21.0
    assert "High Energy" in res.workout_coach_category or "Cortisol" in res.workout_coach_category
    assert res.morning_light_target_min == 20
    assert res.caffeine_cutoff_time == "01:30 PM"
    assert res.evening_digestive_cutoff == "08:00 PM"
    assert "Inositol (40:1)" in res.habit_attribution

    # Clinical Ultrasound & Endocrine Labs
    assert res.ultrasound_follicle_count == 24
    assert res.pcom_detected is True
    assert "free_testosterone_pg_ml" in res.endocrine_labs
    assert len(res.hpo_trajectory_sample) == 6

    # Clinical Dossier PDF / FHIR export
    dossier = engine.export_clinical_dossier(profile)
    assert "pdf" in dossier and "fhir" in dossier
    assert dossier["pdf"].exists()
    assert dossier["fhir"].exists()


def test_endometriosis_engine_calculations():
    """Verify Endometriosis flare hazard, Triple Warning radar, resilience, MRI OCR, and rASRM stage."""
    engine = EndometriosisEngine()
    profile = {
        "participant_id": "PT-ENDO-TEST",
        "pelvic_pain_vas": 8.0,
        "dysmenorrhea_vas": 9.0,
        "dyspareunia_vas": 6.0,
        "dyschezia_vas": 5.0,
        "chronic_pelvic_pain_vas": 7.5,
        "skin_temp_c": 35.8,
        "gsr_tonic_us": 0.48,
        "hrv_rmssd_ms": 22.0,
        "junctional_zone_mm": 13.5,
        "sliding_sign": "Negative (Cul-de-sac Obliterated)",
        "ca125_u_ml": 48.0,
        "hs_crp_mg_l": 3.8,
        "excision_surgery_months_ago": 14.0,
        "quadrant_depths": {
            "left_ovary": {"depth_mm": 5.0, "lesion_type": "Deep Endometrioma"},
            "pouch_of_douglas": {"depth_mm": 6.5, "lesion_type": "Obliteration"},
        }
    }
    res = engine.evaluate(profile=profile, logged_food_triggers=["Gluten-Free", "Heat Applied", "Alcohol"])
    assert isinstance(res, EndometriosisAssessmentResult)
    assert res.inflammatory_flare_hazard_pct > 50.0  # High flare hazard
    assert "Stage III" in res.rasrm_stage or "Stage IV" in res.rasrm_stage
    assert res.overall_pain_vas == 8.0
    assert len(res.menstrual_phase_flare_forecast) == 7

    # 1. Daily Engagement & Resilience
    assert 0.0 <= res.pelvic_flare_resilience_pct <= 100.0
    assert res.triple_warning_detected is True
    assert "Early Warning" in res.inflammatory_warning_alert or "Triple" in res.inflammatory_warning_alert
    assert 0.0 <= res.daily_movement_budget <= 12.0
    assert len(res.movement_coach_category) > 0
    assert res.nocturnal_waso_mins > 0
    assert res.nocturnal_spasms_count >= 0
    assert res.circadian_heat_countdown_s == 1200
    assert len(res.habit_impact_attribution) >= 2

    # 2. 6-Region Anatomical Pelvic Pain Map
    for reg in ("left_adnexa", "right_adnexa", "pouch_of_douglas", "uterosacral_ligaments", "bladder_serosa", "lower_back"):
        assert reg in res.anatomical_pain_map
        assert "localized_vas" in res.anatomical_pain_map[reg]

    # 3. Multi-Domain Pain VAS
    for dom in ("dysmenorrhea", "dyspareunia", "dyschezia", "chronic_pelvic_pain", "overall"):
        assert dom in res.multi_domain_vas

    # 4. Pelvic MRI & DIE OCR parser test
    ocr_sample = (
        "PELVIC MRI REPORT:\n"
        "Retrocervical deep infiltrating endometriosis nodule measuring 12mm noted with negative sliding sign. "
        "Posterior cul-de-sac obliteration. Junctional zone thickness is 14.2 mm with diffuse subendometrial microcysts. "
        "Serum CA-125 is 52 U/mL and hs-CRP is 4.1 mg/L."
    )
    mri_res = engine.parse_pelvic_mri_report(ocr_sample)
    assert mri_res["adenomyosis_detected"] is True
    assert mri_res["junctional_zone_thickness_mm"] == 14.2
    assert "Negative" in mri_res["ultrasound_sliding_sign"]
    assert mri_res["ca125_u_ml"] == 52.0
    assert mri_res["hs_crp_mg_l"] == 4.1

    # 5. Clinical Dossier Export (PDF & FHIR)
    dossier = engine.export_clinical_dossier(profile=profile, result=res)
    assert "pdf" in dossier and "fhir" in dossier
    assert dossier["pdf"].exists()
    assert dossier["fhir"].exists()


def test_diabetes_engine_calculations():
    """Verify Nathan eA1c formula, Time-In-Range, CV%, and HOMA-IR/QUICKI."""
    engine = DiabetesEngine()
    profile = {
        "glucose_mg_dl": 140.0,
        "fasting_glucose_mg_dl": 130.0,
        "fasting_insulin_uIU_ml": 18.0,
        "cgm_glucose_readings": [110, 125, 135, 140, 155, 120, 130, 95],
    }
    res = engine.evaluate(profile=profile)
    assert isinstance(res, DiabetesAssessmentResult)

    # Nathan formula check: (mean_glucose + 46.7) / 28.7
    mean_g = sum(profile["cgm_glucose_readings"]) / len(profile["cgm_glucose_readings"])
    expected_ea1c = (mean_g + 46.7) / 28.7
    assert pytest.approx(res.estimated_hba1c, 0.1) == expected_ea1c

    # HOMA-IR check: (130 * 18) / 405 = 5.777...
    expected_homa = (130.0 * 18.0) / 405.0
    assert pytest.approx(res.homa_ir, 0.05) == expected_homa
    assert "Insulin Resistance" in res.homa_ir_flag

    # Time-In-Range (70-140 mg/dL)
    assert 0.0 <= res.time_in_range_pct <= 100.0
    assert len(res.postprandial_curve_sample) == 8


def test_autonomic_pots_engine_calculations():
    """Verify NASA 10-Minute Active Standing Orthostatic Delta & POTS threshold."""
    engine = AutonomicPOTSEngine()
    profile = {
        "resting_hr_bpm": 68.0,
        "standing_hr_10min_bpm": 105.0,  # Delta = +37 bpm (>= 30 bpm meets criteria)
        "resting_sbp_mmHg": 118.0,
        "standing_sbp_10min_mmHg": 115.0,  # Drop = 3 mmHg (< 20 mmHg, no OH)
        "daily_water_intake_ml": 2800.0,
        "daily_sodium_intake_mg": 4500.0,
    }
    res = engine.evaluate(profile=profile)
    assert isinstance(res, POTSAssessmentResult)
    assert res.orthostatic_delta_hr_bpm == 37.0
    assert res.pots_diagnostic_threshold_met is True
    assert res.fluid_sodium_adherence_pct >= 90.0
    assert len(res.standing_test_timecourse) == 7


def test_thyroid_engine_calculations():
    """Verify Barnes morning BBT nadir, FT3:FT4 ratio, and Katch-McArdle RMR."""
    engine = ThyroidEngine()
    profile = {
        "morning_bbt_c": 35.8,  # Below 36.4°C threshold -> hypothyroid nadir
        "tsh_uIU_ml": 6.8,       # Elevated TSH
        "free_t3_pg_ml": 2.1,
        "free_t4_ng_dl": 1.1,
        "weight_kg": 65.0,
        "body_fat_pct": 28.0,
    }
    res = engine.evaluate(profile=profile)
    assert isinstance(res, ThyroidAssessmentResult)
    assert res.morning_bbt_c == 35.8
    assert res.is_hypothyroid_nadir is True

    # Free T3 : T4 ratio: 2.1 / (1.1 * 10) = 0.1909...
    expected_ratio = 2.1 / (1.1 * 10)
    assert pytest.approx(res.free_t3_t4_conversion_ratio, 0.01) == expected_ratio
    assert res.estimated_rmr_kcal_day > 1000.0
    assert len(res.diurnal_thermal_curve) == 7


# =====================================================================
# 4. SELF-LEARNING TWIN BAYESIAN CALIBRATION TESTS
# =====================================================================

def test_branch_self_learning_twin_adaptation(temp_branch_store):
    """Test Normal-Inverse-Gamma Bayesian conjugate updating for disease branch."""
    twin = BranchSelfLearningTwin(
        branch_id="diabetes",
        patient_id="PT-LEARN-01",
        store=temp_branch_store
    )
    initial_snap = twin.get_snapshot()
    assert initial_snap.sample_count == 0

    # Stream 15 high-quality glucose observations
    simulated_packets = [
        {"glucose_mg_dl": 130 + (i % 5), "signal_quality": 0.95}
        for i in range(15)
    ]
    updated_snap = twin.update_from_observations(simulated_packets)
    assert updated_snap.sample_count == 15
    assert updated_snap.confidence_pct > initial_snap.confidence_pct
    assert "learned_fasting_glucose_anchor" in updated_snap.disease_specific_learned_parameters


# =====================================================================
# 5. UI INTEGRATION TESTS (PATIENT & DOCTOR WORKSTATIONS)
# =====================================================================

def test_disease_branch_views_factory(qapp, temp_branch_store):
    """Verify that factory creates valid QWidget views for each branch."""
    for b_type in DiseaseBranchType:
        twin = BranchSelfLearningTwin(b_type.value, "PT-VIEW-01", store=temp_branch_store)
        view = create_branch_view(b_type.value, twin)
        assert view is not None
        assert view.twin == twin
        view.deleteLater()


def test_patient_app_branch_switching(qapp):
    """Verify Patient App adapts workstation dynamically when switching branch."""
    mode = ModeConfig(mode="demo", port="TEST", baud=115200)
    win = PatientWindow(mode)

    # Initial branch should be PCOS
    assert win.active_branch == DiseaseBranchType.PCOS.value

    # Switch to Endometriosis (index 1)
    endo_idx = [i for i in range(win.branch_combo.count()) if win.branch_combo.itemData(i) == "endometriosis"][0]
    win.branch_combo.setCurrentIndex(endo_idx)
    assert win.active_branch == "endometriosis"
    assert isinstance(win.active_branch_view, EndometriosisBranchView)

    # Switch to Diabetes
    diab_idx = [i for i in range(win.branch_combo.count()) if win.branch_combo.itemData(i) == "diabetes"][0]
    win.branch_combo.setCurrentIndex(diab_idx)
    assert win.active_branch == "diabetes"
    assert isinstance(win.active_branch_view, DiabetesBranchView)

    win.close()


def test_doctor_app_cross_branch_roster_and_twin(qapp):
    """Verify Doctor App aggregates cross-branch patients and renders Disease Clinical Twin."""
    mode = ModeConfig(mode="demo", port="TEST", baud=115200)
    doc_win = DoctorWindow(mode)

    # Verify Disease Clinical Twin tab exists in patient tabs
    assert "Disease Clinical Twin" in doc_win.patient_tab_names

    # Verify branch filter dropdown exists
    assert hasattr(doc_win, "branch_filter")
    assert doc_win.branch_filter.count() >= 6  # All + 5 branches

    # Open a branch patient case
    doc_win._open_case("BRANCH::endometriosis::PT-ENDO-999")
    assert doc_win.current_branch_id == "endometriosis"
    assert doc_win._detect_patient_branch() == "endometriosis"
    assert "Disease Clinical Twin" in doc_win.patient_tab_widgets

    doc_win.close()


def test_patient_window_branch_boot_and_start_sh(qapp):
    """Verify PatientWindow boots directly into specific branch and START.sh routes are valid."""
    from pathlib import Path
    import subprocess

    mode = ModeConfig(mode="demo", port="TEST", baud=115200)

    for branch_key in ["pcos", "endometriosis", "diabetes", "autonomic_pots", "thyroid"]:
        win = PatientWindow(mode, branch=branch_key)
        assert win.active_branch == branch_key
        assert win.initial_page == "disease_workstation"
        meta = get_branch_meta(branch_key)
        assert meta.display_name in win.windowTitle()
        win.close()

    # Verify START.sh contains all 5 patient branch commands and menu options
    start_sh = Path(__file__).resolve().parents[1] / "START.sh"
    content = start_sh.read_text(encoding="utf-8")
    assert "patient-pcos" in content
    assert "patient-endo" in content
    assert "patient-diabetes" in content
    assert "patient-pots" in content
    assert "patient-thyroid" in content
    assert "Patient Workstation — PCOS & Reproductive-Endocrine Twin" in content
    assert "Patient Workstation — Endometriosis & Adenomyosis Twin" in content
    assert "Patient Workstation — Type 2 Diabetes & Cardiometabolic Twin" in content
    assert "Patient Workstation — POTS & Autonomic Dysregulation Twin" in content
    assert "Patient Workstation — Thyroid & Basal Metabolism Twin" in content


def test_pcos_endocrine_lab_ocr_parser():
    """Verify PCOS endocrine lab and ovarian morphology OCR parsing."""
    engine = PCOSEngine()
    sample_ocr = (
        "REPRODUCTIVE ENDOCRINE LAB REPORT:\n"
        "Free Testosterone: 5.6 pg/mL (elevated)\n"
        "Total Serum Testosterone: 68.5 ng/dL\n"
        "DHEA-S: 345 ug/dL\n"
        "LH: 15.2 mIU/mL\n"
        "FSH: 5.1 mIU/mL\n"
        "Fasting Insulin: 18.2 uIU/mL\n"
        "AMH: 7.8 ng/mL\n"
        "SHBG: 22.0 nmol/L\n"
        "Ultrasound Findings: Antral Follicle Count: 18, Ovarian Volume: 12.8 cm3\n"
    )
    parsed = engine.parse_endocrine_lab_report(sample_ocr)
    assert parsed["free_testosterone_pg_ml"] == 5.6
    assert parsed["serum_testosterone_ng_dl"] == 68.5
    assert parsed["dhea_s_ug_dl"] == 345.0
    assert parsed["lh_miu_ml"] == 15.2
    assert parsed["fsh_miu_ml"] == 5.1
    assert parsed["fasting_insulin_uIU_ml"] == 18.2
    assert parsed["amh_ng_ml"] == 7.8
    assert parsed["shbg_nmol_l"] == 22.0
    assert parsed["follicle_count"] == 18
    assert parsed["ovarian_volume_cm3"] == 12.8


def test_all_disease_branch_views_interactivity_and_persistence(qapp):
    """Verify all 5 disease workstation UIs support interactive timers, simulators, and state persistence."""
    from src.disease_branches.isolated_branch_store import GLOBAL_BRANCH_STORE

    # 1. Endometriosis View
    twin_endo = BranchSelfLearningTwin(branch="endometriosis")
    v_endo = EndometriosisBranchView(twin_endo)
    v_endo._select_anatomy_region("pouch_of_douglas")
    assert twin_endo.profile["selected_anatomy_region"] == "pouch_of_douglas"
    loaded_endo = GLOBAL_BRANCH_STORE.get_profile("endometriosis", twin_endo.participant_id)
    assert loaded_endo.get("selected_anatomy_region") == "pouch_of_douglas"

    # 2. Diabetes View
    twin_diab = BranchSelfLearningTwin(branch="diabetes")
    v_diab = DiabetesBranchView(twin_diab)
    v_diab._simulate_carb_meal(50.0)
    assert "simulated_peak_glucose" in twin_diab.profile
    assert twin_diab.profile["last_carb_load_g"] == 50.0
    loaded_diab = GLOBAL_BRANCH_STORE.get_profile("diabetes", twin_diab.participant_id)
    assert loaded_diab.get("last_carb_load_g") == 50.0

    # 3. POTS View
    twin_pots = BranchSelfLearningTwin(branch="autonomic_pots")
    twin_pots.profile["daily_water_intake_ml"] = 1250.0
    v_pots = POTSBranchView(twin_pots)
    prev_w = float(twin_pots.profile.get("daily_water_intake_ml", 1250))
    v_pots._add_fluid(500, 1000)
    assert twin_pots.profile["daily_water_intake_ml"] == prev_w + 500
    v_pots._run_stand_test()
    loaded_pots = GLOBAL_BRANCH_STORE.get_profile("autonomic_pots", twin_pots.participant_id)
    assert loaded_pots.get("daily_water_intake_ml") == prev_w + 500

    # 4. Thyroid View
    twin_thy = BranchSelfLearningTwin(branch="thyroid")
    v_thy = ThyroidBranchView(twin_thy)
    v_thy._set_levo_dose(100.0)
    assert twin_thy.profile["levothyroxine_mcg"] == 100.0
    loaded_thy = GLOBAL_BRANCH_STORE.get_profile("thyroid", twin_thy.participant_id)
    assert loaded_thy.get("levothyroxine_mcg") == 100.0

    # 5. PCOS View
    twin_pcos = BranchSelfLearningTwin(branch="pcos")
    v_pcos = PCOSBranchView(twin_pcos)
    v_pcos._on_cycle_day_changed(21)
    assert twin_pcos.profile["cycle_day"] == 21
    loaded_pcos = GLOBAL_BRANCH_STORE.get_profile("pcos", twin_pcos.participant_id)
    assert loaded_pcos.get("cycle_day") == 21


def test_disease_branches_full_interaction_suite(qapp):
    """Verify newly added daily engagement and clinical features across all 5 branches."""
    from src.disease_branches.isolated_branch_store import GLOBAL_BRANCH_STORE

    # 1. Endometriosis: Spasm logging, surgical therapy recalculation, sample MRI loader
    twin_endo = BranchSelfLearningTwin(branch="endometriosis", participant_id="PT-ENDO-001")
    v_endo = EndometriosisBranchView(twin_endo)
    init_spasms = int(twin_endo.profile.get("nocturnal_spasms_count", 0))
    v_endo._log_spasm_episode()
    assert twin_endo.profile["nocturnal_spasms_count"] == init_spasms + 1

    v_endo.surg_months_spin.setValue(24.0)
    v_endo.surg_med_combo.setCurrentIndex(1)  # Elagolix
    assert twin_endo.profile["months_since_excision"] == 24.0
    assert "Elagolix" in twin_endo.profile["medication_suppression"]

    v_endo._load_sample_mri_report()
    assert "Retrocervical DIE nodule" in v_endo.mri_text_edit.toPlainText()
    v_endo._parse_mri_report()
    assert twin_endo.profile["junctional_zone_mm"] == 13.5

    # 2. Diabetes: Sidebar anchors, dawn check simulator, sample lab loader
    twin_diab = BranchSelfLearningTwin(branch="diabetes", participant_id="PT-DIAB-001")
    v_diab = DiabetesBranchView(twin_diab)
    # Check all main.py sidebar navigation keys are anchored
    required_diab_keys = [
        "diab_metabolic_recovery", "diab_strain_budget", "diab_dawn_radar",
        "diab_walk_coach", "diab_habit_journal", "diab_glycemic_tir",
        "diab_postprandial_sim", "diab_cardiometabolic_panel", "diab_lab_ocr", "diab_dossier_export"
    ]
    for k in required_diab_keys:
        assert k in v_diab.section_anchors, f"Key {k} missing from DiabetesBranchView.section_anchors"

    v_diab._simulate_dawn_check()
    assert twin_diab.profile["fasting_glucose_mg_dl"] > 118.0

    v_diab._load_sample_diab_lab()
    assert "Fasting Plasma Glucose" in v_diab.lab_text_edit.toPlainText()
    v_diab._parse_lab_report()
    assert float(twin_diab.profile["fasting_glucose_mg_dl"]) == 128.0

    # 3. POTS: Fluid reset, sample tilt loader, stand test runner
    twin_pots = BranchSelfLearningTwin(branch="autonomic_pots", participant_id="PT-POTS-001")
    v_pots = POTSBranchView(twin_pots)
    v_pots._add_fluid(500, 1000)
    assert v_pots.water_ml > 0
    v_pots._reset_fluid_intake()
    assert v_pots.water_ml == 0.0
    assert v_pots.sodium_mg == 0.0

    v_pots._load_sample_tilt_report()
    assert "TILT-TABLE" in v_pots.tilt_text_edit.toPlainText()
    v_pots._parse_tilt_report()
    assert twin_pots.profile["supine_hr_bpm"] == 68.0

    # 4. Thyroid: Morning BBT logging, sample loader
    twin_thy = BranchSelfLearningTwin(branch="thyroid", participant_id="PT-THYR-001")
    v_thy = ThyroidBranchView(twin_thy)
    v_thy.bbt_spin.setValue(35.92)
    v_thy._log_morning_bbt()
    assert twin_thy.profile["morning_bbt_c"] == 35.92

    v_thy._load_sample_thyroid_report()
    assert "TSH" in v_thy.thyroid_text_edit.toPlainText()
    v_thy._parse_thyroid_report()
    assert twin_thy.profile["tsh_uIU_ml"] == 4.85

    # 5. PCOS: Circadian gate timers, spearmint tea switch, ultrasound scan, sample lab loader
    twin_pcos = BranchSelfLearningTwin(branch="pcos", participant_id="PT-PCOS-001")
    v_pcos = PCOSBranchView(twin_pcos)
    assert "cutoff" in v_pcos._get_caffeine_cutoff_str().lower()
    assert "stop" in v_pcos._get_digestive_cutoff_str().lower() or "fasting" in v_pcos._get_digestive_cutoff_str().lower()

    v_pcos._switch_to_spearmint_tea()
    assert "Spearmint Tea" in twin_pcos.profile["active_habits"]
    assert twin_pcos.profile["caffeine_cutoff_adhered"] is True

    v_pcos._start_digestive_fast()
    assert twin_pcos.profile["evening_digestive_fast"] is True

    v_pcos.sun_timer_seconds = 1
    v_pcos._on_sun_timer_tick()
    assert twin_pcos.profile.get("morning_sunlight_completed") is True

    v_pcos._scan_ultrasound_sonogram()
    assert twin_pcos.profile["ultrasound_follicle_count"] == 16
    assert twin_pcos.profile["ovarian_volume_cm3"] == 12.4

    v_pcos._load_sample_pcos_lab()
    assert "ENDOCRINE" in v_pcos.pcos_lab_text_edit.toPlainText()
    v_pcos._parse_endocrine_labs()
    assert twin_pcos.profile["free_testosterone_pg_ml"] == 5.4

    # 6. Telemetry updates across all 5 branches (Connected vs Disconnected Standby)
    live_sample = {"hr_bpm": 84.0, "rmssd_ms": 42.0, "skin_temp_c": 36.2, "gsr_tonic": 0.40}
    for view in [v_endo, v_diab, v_pots, v_thy, v_pcos]:
        # Live connected
        view.update_live_telemetry(live_sample, connected=True)
        # Disconnected standby
        view.update_live_telemetry(None, connected=False)



