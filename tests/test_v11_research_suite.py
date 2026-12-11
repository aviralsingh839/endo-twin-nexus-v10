"""Consolidated V11 Research Dynamics, Conformal Rigor & Hybrid Integrity Test Suite."""
from __future__ import annotations

import math
import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression

from src.research_dynamics import (
    ClinicalAssessmentUnavailable,
    Controller,
    LocalAuth,
    ResearchStore,
    align_series,
    analyze,
    comparative_ablation,
    conformal_set,
    conformal_threshold,
    desynchronization,
    detect_activity,
    fit_recovery,
    forecast_local_level,
    import_observations,
    lagged_correlation,
    measured_features,
    nested_grouped,
    network,
    online_change_probability,
    rank_observations,
    recovery_models,
    redundancy,
    require_simulated,
    rolling_resilience,
    segment_annotated_event,
    signature,
    spectral_coherence,
    validate_and_deduplicate,
    walk_forward,
    weighted_edi,
)
from src.endo_twin.uncertainty.general_uncertainty import ConformalClinicalClassifier


def test_echo_recovery_and_bootstrap():
    t = np.arange(0.0, 120.0, 1.0)
    rng = np.random.default_rng(7)
    y = 70.0 + 30.0 * np.exp(-t / 22.0) + rng.normal(0.0, 0.4, len(t))
    fit = fit_recovery(t, y, baseline=70.0)
    assert abs(fit["tau_s"] - 22.0) < 2.0
    assert fit["r2"] > 0.95

    comp = recovery_models(t, y, baseline=70.0, bootstrap=30, seed=7)
    assert comp["model_selection"] in ("single_exponential", "bi_exponential")
    assert comp["tau_ci95_s"] is not None
    assert comp["tau_ci95_s"][0] < comp["tau_s"] < comp["tau_ci95_s"][1]


def test_segment_annotated_event():
    t = np.arange(0.0, 160.0, 1.0)
    y = np.where(t < 40.0, 72.0, 72.0 + 28.0 * np.exp(-(t - 40.0) / 20.0))
    res = segment_annotated_event(t, y, event_end=40.0, baseline_start=0.0, baseline_end=35.0, recovery_end=150.0)
    assert abs(res["tau_s"] - 20.0) < 1.0


def test_sync_alignment_network_and_edi():
    rng = np.random.default_rng(11)
    t = np.arange(0.0, 200.0, 1.0)
    x = rng.normal(size=len(t))
    y = np.r_[np.zeros(4), x[:-4]] + 0.1 * rng.normal(size=len(t))

    lag = lagged_correlation(x, y, dt=1.0, max_lag_s=8.0)
    assert lag["lag_s"] == 4.0
    assert lag["r"] > 0.85

    grid, aligned = align_series({"a": (t, x), "b": (t, y)}, step=1.0)
    assert len(grid) == len(t)
    assert set(aligned) == {"a", "b"}

    net = network({"a": (t, x), "b": (t, y)}, step=1.0, max_lag_s=8.0, surrogates=39, seed=11)
    assert len(net["edges"]) == 1
    assert net["edges"][0]["p_shift"] < 0.1

    edi = weighted_edi(net["edges"], [{"x": "a", "y": "b", "r": 0.2, "n": 150}])
    assert edi["edi"] > 0.5

    coh = spectral_coherence(np.sin(2 * np.pi * 0.1 * np.arange(300)), np.sin(2 * np.pi * 0.1 * np.arange(300)), fs=1.0)
    assert max(coh["coherence"]) > 0.9

    d = desynchronization([[1.0, 0.8], [0.8, 1.0]], [[1.0, 0.2], [0.2, 1.0]])
    assert abs(d["edi"] - 0.6) < 1e-6


def test_activity_detection_and_telemetry_filter():
    t = np.arange(0.0, 30.0, 0.2)
    xyz = np.zeros((len(t), 3))
    xyz[:, 2] = 1.0
    rng = np.random.default_rng(3)
    active_mask = (t >= 8.0) & (t <= 14.0)
    xyz[active_mask] += rng.normal(0.0, 0.4, (active_mask.sum(), 3))
    bouts = detect_activity(t, xyz, threshold=0.12, min_active_s=3.0, quiet_s=4.0)
    assert len(bouts) == 1
    assert bouts[0]["kind"] == "motion_bout_candidate"

    clean = measured_features({
        "available_channels": {"ppg": True, "skin_temperature": True, "gsr": True},
        "ppg_quality": 0.85,
        "hr_bpm": 74.0,
        "rmssd_ms": 42.0,
        "temperature_provenance": "SKIN_SENSOR",
        "skin_temp_c": 35.8,
        "gsr_tonic": 1.2,
    })
    assert set(clean) == {"hr_bpm", "rmssd_ms", "skin_temp_c", "gsr_tonic"}


def test_forecast_des_query_and_controller():
    rng = np.random.default_rng(5)
    vals = np.r_[rng.normal(0.0, 1.0, 60), rng.normal(6.0, 1.0, 40)]
    resil = rolling_resilience(vals, window=20)
    assert len(resil) > 0

    fc = forecast_local_level(vals[:50], horizon=5)
    assert len(fc["mean"]) == 5
    wf = walk_forward(vals[:50], initial=20)
    assert wf["n"] == 30

    cp = online_change_probability(vals, hazard=0.05, noise_variance=1.0, prior_mean=0.0)
    assert max(cp[58:68]) > 0.3

    sig = signature({"hr_bpm": 82.0}, {"hr_bpm": [70, 72, 71, 69, 73, 70, 71, 72, 68, 70]})
    assert sig["features"]["hr_bpm"]["z"] > 5.0

    red = redundancy(rng.normal(size=(20, 3)))
    assert red["rank"] == 3

    ranked = rank_observations(
        np.diag([2.0, 0.5]),
        [
            {"name": "high_info", "sensitivity": [1.0, 0.0], "noise_variance": 0.1, "cost": 0.2},
            {"name": "low_info", "sensitivity": [0.0, 1.0], "noise_variance": 1.0, "cost": 0.5},
        ],
    )
    assert ranked[0]["name"] == "high_info"

    ctrl = Controller()
    assert ctrl.step(0.0, True, 0.9)[0] == "EVENT"
    assert ctrl.step(5.0, False, 0.9)[0] == "RECOVERY"
    assert ctrl.step(50.0, False, 0.9, tau_width=0.2, lag_width=1.0)[0] == "PASSIVE"


def test_grouped_cv_conformal_and_ablation():
    rng = np.random.default_rng(13)
    n_participants = 40
    groups = np.repeat(np.arange(n_participants), 2)
    y_p = np.array([i % 2 for i in range(n_participants)])
    y = np.repeat(y_p, 2)
    X = rng.normal(size=(len(y), 6)) + y[:, None] * 1.4

    cv_res = nested_grouped(X, y, groups, outer=4, inner=3, seed=13, bootstrap=50)
    assert cv_res["participants"] == n_participants
    assert cv_res["metrics"]["roc_auc"] > 0.8

    q = conformal_threshold(np.linspace(0.05, 0.95, 20), np.array([0] * 10 + [1] * 10), alpha=0.1)
    cs = conformal_set(0.95, q)
    assert "prediction_set" in cs and "abstain" in cs

    fg = {k: [i] for i, k in enumerate(["symptoms", "wearable", "baseline", "recovery", "sync", "context"])}
    ab = comparative_ablation(X, y, groups, fg, outer=4, inner=3, seed=13, bootstrap=30)
    assert set(ab["models"]) == set("ABCDEFGH")

    # V11 ConformalClinicalClassifier must fail closed on tiny calibration set
    clf = ConformalClinicalClassifier(base_estimator=LogisticRegression(), confidence_level=0.90)
    with pytest.raises(ValueError, match="Insufficient independent calibration"):
        clf.fit(X[:20], y[:20])
    clf.fit(X, y)
    preds = clf.predict_conformal(X[:4])
    assert len(preds) == 4
    assert all(p.prediction_interval is None for p in preds)


def test_store_auth_sense_and_workbench(tmp_path):
    store = ResearchStore(tmp_path / "research.sqlite")
    sid = store.start("P001", "live", "CONSENT-2026-01")
    for i in range(120):
        hr = 70.0 if i < 30 else 70.0 + 30.0 * math.exp(-(i - 30) / 20.0)
        assert store.append("P001", sid, {"timestamp_s": float(i), "hr_bpm": hr, "provenance": "LIVE_HARDWARE"})
    with pytest.raises(PermissionError):
        store.read("P002", sid)

    rows = store.read("P001", sid)
    echo = analyze(rows, {"kind": "echo", "metric": "hr_bpm", "baseline_start": 0, "baseline_end": 25, "event_end": 30, "recovery_end": 119})
    assert abs(echo["tau_s"] - 20.0) < 1.5

    auth = LocalAuth("super-secret-passphrase-123")
    tok, code = auth.login("super-secret-passphrase-123")
    assert code == 200 and auth.valid(tok)
    auth.revoke(tok)
    assert not auth.valid(tok)

    csv_file = tmp_path / "labs.csv"
    csv_file.write_text(
        "participant_id,timestamp,analyte,value,unit,source,provenance\n"
        "P001,2026-11-29T10:00:00Z,LH,8.5,mIU/mL,QuestLab,external_lab_report\n"
        "P001,2026-11-29T10:00:00Z,LH,8.5,mIU/mL,QuestLab,external_lab_report\n",
        encoding="utf-8",
    )
    recs = validate_and_deduplicate(import_observations(csv_file))
    assert len(recs) == 1 and recs[0]["analyte"] == "lh"

    with pytest.raises(ClinicalAssessmentUnavailable):
        require_simulated({"clinical_provenance": "live"})
    require_simulated({"clinical_provenance": "simulated"})


def test_v11_final_engineering_precision_wavelet_var_and_des(tmp_path):
    import struct
    from src.research_dynamics import (
        alert_evaluation,
        delay_precision,
        estimate_clock_mapping,
        historical_signature,
        independent_calibration,
        measurement_candidates,
        multivariate_forecast,
        recovery_precision,
        session_features,
        wavelet_relationship,
    )
    from src.serial_io.ble_reader import telemetry_to_sensor_sample, unpack_nexus_packet

    # 1. Gap-aware recovery_precision and delay_precision
    rng = np.random.default_rng(19)
    t = np.arange(0.0, 120.0, 1.0)
    y = 70.0 + 28.0 * np.exp(-t / 18.0) + rng.normal(0.0, 0.4, len(t))
    rp = recovery_precision(t, y, np.full(15, 70.0), event_end=0.0, step=1.0, bootstrap=30, seed=19)
    assert abs(rp["tau_s"] - 18.0) < 2.0
    assert rp["tau_ci95_s"] is not None

    u = rng.normal(size=120)
    v = np.r_[np.zeros(3), u[:-3]] + 0.1 * rng.normal(size=120)
    dp = delay_precision(t, u, v, step=1.0, max_lag_s=6.0, bootstrap=40, block_s=12.0, seed=19)
    assert dp["lag_s"] == 3.0
    assert dp["lag_ci95_s"] is not None

    # 2. Clock drift mapping
    dev = np.arange(0.0, 60.0, 1.0)
    host = 1000.0 + dev * 1.0002 + rng.uniform(0.0, 0.01, len(dev))
    cm = estimate_clock_mapping(dev, host)
    assert abs(cm["drift_ppm"] - 200.0) < 100.0

    # 3. Morlet wavelet coherence & PLV
    tw = np.arange(0.0, 200.0, 1.0)
    s1 = np.sin(2 * np.pi * 0.1 * tw) + 0.05 * rng.normal(size=len(tw))
    s2 = np.sin(2 * np.pi * 0.1 * tw + 0.3) + 0.05 * rng.normal(size=len(tw))
    wr = wavelet_relationship(s1, s2, fs=1.0, frequencies=[0.1, 0.2])
    assert wr["phase_locking"][0] > 0.9

    # 4. Multivariate Ridge VAR forecast & alert evaluation
    mat = np.column_stack([np.sin(0.1 * np.arange(90)), np.cos(0.1 * np.arange(90))]) + 0.05 * rng.normal(size=(90, 2))
    mf = multivariate_forecast(mat, horizon=4, initial=40)
    assert len(mf["mean"]) == 4 and len(mf["mae"]) == 2
    ae = alert_evaluation(np.arange(0.0, 50.0, 1.0), np.arange(50) == 10, [15.0], lead_window_s=10.0)
    assert ae["detected"] == 1 and ae["false_alerts"] == 0

    # 5. Independent participant-level conformal calibration
    n_p = 60
    X = rng.normal(size=(n_p, 4))
    y_lbl = np.array([i % 2 for i in range(n_p)])
    X += y_lbl[:, None] * 1.5
    g = np.array([f"P{i:03d}" for i in range(n_p)])
    ic = independent_calibration(X[:24], y_lbl[:24], g[:24], X[24:44], y_lbl[24:44], g[24:44], X[44:], y_lbl[44:], g[44:])
    assert ic["test_participants"] == 16 and 0.0 <= ic["coverage"] <= 1.0

    # 6. ResearchStore v2 lab persistence + longitudinal DES + measurement_candidates
    store = ResearchStore(tmp_path / "v2.sqlite")
    lid = store.add_lab("P001", {
        "timestamp": "2026-11-29T10:00:00Z",
        "analyte": "LH",
        "value": 9.2,
        "unit": "mIU/mL",
        "source": "Quest",
        "provenance": "external_lab_report",
    })
    store.review_lab("P001", lid, "accepted", "REV-001")
    labs = store.labs("P001")
    assert len(labs) == 1 and labs[0]["review_status"] == "accepted"

    sid = store.start("P001", "live", "CONSENT-V2")
    rows = [{"timestamp_s": 1700000000.0 + i, "hr_bpm": 70.0 + 0.2 * math.sin(i / 5.0), "skin_temp_c": 36.2, "gsr_tonic": 1.1, "provenance": "LIVE_HARDWARE"} for i in range(150)]
    for r in rows:
        store.append("P001", sid, r)
    store.close("P001", sid)
    sf = session_features(store.read_complete("P001", sid))
    store.record_des("P001", sid, "resting", sf)
    assert len(store.longitudinal("P001")) == 1

    hist = [
        {"session": f"S{k}", "context": "resting", "start_s": 1700000000.0 - (k + 1) * 86400.0, "end_s": 1700000150.0 - (k + 1) * 86400.0, "features": {"hr_bpm.median": 69.0 + 0.3 * (k % 3)}}
        for k in range(10)
    ]
    hs = historical_signature(sf, hist, context="resting", minimum=8)
    assert hs["reference_session_count"] == 10
    mc = measurement_candidates(hs)
    assert "candidates" in mc

    # 7. 29-byte V11 BLE packet decoding & NaN lux honesty
    pkt29 = struct.pack("<IHHhhHHHhhhBHH", 12345, 500, 300, 3650, 2400, 5000, 1013, 0, 0, 0, 981, 72, 830, 1)
    telem = unpack_nexus_packet(pkt29)
    assert abs(telem.accel_z - 1.0) < 1e-6
    sample = telemetry_to_sensor_sample(telem)
    assert math.isnan(sample.lux)
