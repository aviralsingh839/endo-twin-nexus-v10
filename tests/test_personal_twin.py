from __future__ import annotations

import time
from types import SimpleNamespace

from src.personal_twin import profile_store
from src.personal_twin.adaptive_model import PersonalAdaptiveModel


def test_profile_state_and_adaptive_learning(tmp_path, monkeypatch):
    monkeypatch.setattr(profile_store, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(profile_store, "EVENTS_PATH", tmp_path / "events.jsonl")
    monkeypatch.setattr(profile_store, "DATA_DIR", tmp_path)

    profile = profile_store.save_profile({
        "participant_id": "PT-TEST",
        "age_years": 18,
        "height_cm": 165,
        "weight_kg": 60,
        "bmi": 22.04,
        "provenance": "USER-ENTERED",
    })
    assert profile["profile"]["participant_id"] == "PT-TEST"

    model = PersonalAdaptiveModel("PT-TEST")
    for i in range(8):
        model.observe(
            SimpleNamespace(
                timestamp_s=time.time(),
                hr_bpm=72.0 + (i % 2),
                rmssd_ms=40.0,
                skin_temp_c=32.5,
                gsr_tonic=500.0,
                activity_level=20.0,
                stress_index=30.0,
                sleep_probability=70.0,
                signal_quality=0.9,
            ),
            quality=0.9,
        )
    snap = model.snapshot()
    assert snap["samples"] == 8
    assert snap["metrics"]["hr_bpm"]["samples"] >= 7
    assert snap["metrics"]["hr_bpm"]["std"] if "std" in snap["metrics"]["hr_bpm"] else True
    assert (tmp_path / "events.jsonl").exists()


def test_multiple_people_are_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(profile_store, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(profile_store, "EVENTS_PATH", tmp_path / "events.jsonl")
    monkeypatch.setattr(profile_store, "DATA_DIR", tmp_path)

    profile_store.save_profile({"participant_id": "PT-A", "alias": "A", "age_years": 20})
    profile_store.save_profile({"participant_id": "PT-B", "alias": "B", "age_years": 21})

    a = PersonalAdaptiveModel("PT-A")
    b = PersonalAdaptiveModel("PT-B")
    feature = SimpleNamespace(
        timestamp_s=time.time(),
        hr_bpm=70.0,
        rmssd_ms=40.0,
        skin_temp_c=32.0,
        gsr_tonic=10.0,
        activity_level=20.0,
        stress_index=30.0,
        sleep_probability=70.0,
        signal_quality=0.9,
    )
    a.observe(feature, quality=0.9)
    a.flush()

    assert PersonalAdaptiveModel("PT-A").snapshot()["samples"] == 1
    assert PersonalAdaptiveModel("PT-B").snapshot()["samples"] == 0
    profile_store.select_participant("PT-B")
    assert profile_store.get_profile()["participant_id"] == "PT-B"
    assert profile_store.get_learning()["samples"] == 0

def test_patient_scoped_baseline_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(profile_store, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(profile_store, "EVENTS_PATH", tmp_path / "events.jsonl")
    monkeypatch.setattr(profile_store, "DATA_DIR", tmp_path)

    from src.personal_twin import baseline_store
    monkeypatch.setattr(baseline_store, "DATA_DIR", tmp_path)

    from src.data_models import FeatureVector
    profile_store.save_profile({"participant_id": "PT-BASE", "patient_name": "Baseline Person"})

    rows = [
        FeatureVector(
            timestamp_s=time.time() + i,
            hr_bpm=70.0 + (i % 3),
            rmssd_ms=40.0,
            activity_level=20.0,
            gsr_tonic=10.0,
            signal_quality=0.9,
        )
        for i in range(70)
    ]
    baseline = baseline_store.baseline_engine("PT-BASE").capture_from_features(
        rows, min_samples=60, min_duration_s=None
    )
    assert baseline.has_data
    assert baseline.samples == 70
    assert baseline_store.baseline_summary("PT-BASE")["available"]
    assert (tmp_path / "baselines" / "PT-BASE.json").exists()



def test_pcod_progress_panel_source_contract():
    import ast
    from pathlib import Path

    path = Path(__file__).parents[1] / "src" / "ui" / "pcos_complication_panel.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)

    assert "class PCODProgressPanel" in source
    assert "raw = value.get(key, default)" in source
    assert "self.hr_graph = Sparkline" in source
    assert "self.hrv_graph = Sparkline" in source

    functions = {
        node.name for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert {"_to_feature", "set_context"}.issubset(functions)


def test_more_than_five_people_persistence_and_isolation(tmp_path, monkeypatch):
    """Verify that adding, updating, and querying more than 5 people does not delete or overwrite data."""
    monkeypatch.setattr(profile_store, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setattr(profile_store, "EVENTS_PATH", tmp_path / "events.jsonl")
    monkeypatch.setattr(profile_store, "DATA_DIR", tmp_path)

    n_people = 10
    # Register 10 people
    for i in range(n_people):
        pid = f"PATIENT-{i:03d}"
        profile_store.save_profile({
            "participant_id": pid,
            "patient_name": f"Person {i}",
            "age_years": 20 + i,
            "bmi": 21.0 + i * 0.5,
        })

    # Verify all 10 profiles exist
    profiles = profile_store.list_profiles()
    assert len(profiles) >= 10, f"Expected at least 10 profiles, got {len(profiles)}"
    profile_pids = {p["participant_id"] for p in profiles}
    for i in range(n_people):
        pid = f"PATIENT-{i:03d}"
        assert pid in profile_pids, f"{pid} missing from profiles"

    # Observe features for all 10 people
    for i in range(n_people):
        pid = f"PATIENT-{i:03d}"
        model = PersonalAdaptiveModel(pid)
        for s in range(6):
            model.observe(
                SimpleNamespace(
                    timestamp_s=time.time() + s,
                    hr_bpm=70.0 + i + s,
                    rmssd_ms=45.0,
                    skin_temp_c=36.5,
                    gsr_tonic=300.0,
                    activity_level=10.0,
                    signal_quality=0.9,
                ),
                quality=0.9,
            )
        model.flush()

    # Re-read state fresh from disk
    state = profile_store.load_state()
    assert len(state.get("people", {})) >= 10
    for i in range(n_people):
        pid = f"PATIENT-{i:03d}"
        person_rec = state["people"].get(pid)
        assert person_rec is not None, f"Person {pid} was deleted!"
        assert person_rec["profile"]["patient_name"] == f"Person {i}"
        assert person_rec["learning"]["samples"] == 6, f"Learning samples wiped for {pid}!"

