"""Automated end-to-end tests for the isolated ENDO-TWIN Cloud Sync & Compute Server."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from app import create_server  # noqa: E402
from client_sdk import CloudSyncClient, CloudSyncError  # noqa: E402


@pytest.fixture()
def live_server_url(tmp_path):
    server = create_server("127.0.0.1", 0, db_path=tmp_path / "test_cloud.db")
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


def test_full_pc_mobile_doctor_sync_and_isolation(live_server_url):
    # 1) Doctor registers at clinic workstation
    doctor = CloudSyncClient(live_server_url)
    doc_reg = doctor.register("dr_sharma", "ClinicPass123", role="doctor", display_name="Dr. Priya Sharma")
    assert doc_reg["user"]["role"] == "doctor"

    # 2) Patient A creates self-learned profile on PC with username/password + self-learned baseline
    pc_baseline = {
        "resting_hr": {"mean": 68.0, "std": 3.0},
        "hrv_rmssd": {"mean": 52.0, "std": 6.0},
        "bbt_c": {"mean": 36.55, "std": 0.12},
    }
    patient_pc = CloudSyncClient(live_server_url)
    reg_a = patient_pc.register(
        "ananya01",
        "MySecret99",
        role="patient",
        display_name="Ananya",
        doctor_username="dr_sharma",
        baseline=pc_baseline,
    )
    patient_a_id = reg_a["user"]["patient_id"]
    assert patient_a_id.startswith("PT-")

    # 3) Patient A logs into Android phone at home with SAME username/password -> gets self-learned baseline immediately
    mobile = CloudSyncClient(live_server_url)
    login_res = mobile.login("ananya01", "MySecret99")
    assert login_res["baseline"]["metrics"]["resting_hr"]["mean"] == 68.0

    # Wrong password must be rejected
    with pytest.raises(CloudSyncError) as exc_info:
        CloudSyncClient(live_server_url).login("ananya01", "WrongPass")
    assert exc_info.value.status_code == 401

    # 4) Mobile sends sensor + biomarker inputs to server -> server computes using PC self-learned Z-scores!
    comp = mobile.compute_branch(
        "pcos",
        {
            "cycle_days": 42,
            "lh_fsh": 2.6,
            "follicles": 22,
            "bmi": 27.0,
            "hyperandrogenism": True,
            "resting_hr": 77.0,  # +3.0 SD above her 68.0 self-learned mean!
            "hrv_rmssd": 34.0,   # -3.0 SD below her 52.0 self-learned mean!
        },
    )
    assert comp["used_self_learned_baseline"] is True
    assert comp["personal_z_scores"]["resting_hr"] == 3.0
    assert comp["personal_z_scores"]["hrv_rmssd"] == -3.0
    assert comp["risk_score"] > 0.65
    assert "NOT a medical device" in comp["disclaimer"]

    # 5) Mobile syncs cycle & symptom events back to server
    sync_res = mobile.sync_events(
        [
            {"event_type": "cycle", "cycle_day": 14, "bbt_c": 36.7},
            {"event_type": "symptom", "symptom_type": "Fatigue", "severity": 7},
        ],
        source_device="android_mobile",
    )
    assert sync_res["stored_events"] == 2

    # 6) Doctor PC (far away) fetches linked patients & sees Patient A's live assessment!
    doc_list = doctor.list_doctor_patients()
    assert len(doc_list["patients"]) == 1
    assert doc_list["patients"][0]["patient_id"] == patient_a_id
    assert doc_list["patients"][0]["has_self_learned_baseline"] is True
    assert doc_list["patients"][0]["latest_assessment"]["branch_id"] == "pcos"

    doc_summary = doctor.get_summary(patient_a_id)
    assert len(doc_summary["recent_computations"]) == 1
    assert len(doc_summary["recent_events"]) == 2

    # 7) STRICT PATIENT ISOLATION: Patient B must NEVER read Patient A's data!
    patient_b = CloudSyncClient(live_server_url)
    patient_b.register("meera02", "AnotherPass99", role="patient")
    with pytest.raises(CloudSyncError) as iso_err:
        patient_b.get_summary(patient_a_id)
    assert iso_err.value.status_code == 403
    with pytest.raises(CloudSyncError) as iso_err2:
        patient_b.get_baseline(patient_a_id)
    assert iso_err2.value.status_code == 403
