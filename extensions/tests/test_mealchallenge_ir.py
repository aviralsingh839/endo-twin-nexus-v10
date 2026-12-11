import numpy as np

from extensions.mealchallenge_ir import FS, benchmark, participant_folds, window_features, meal_features


def _ppg(sec, rng, hr=70):
    t = np.arange(sec * FS) / FS
    return 2000 + 400 * np.sin(2 * np.pi * hr / 60 * t + rng.normal(0, .02, t.size).cumsum() * .01)


def test_zero_participant_overlap():
    g = np.repeat(np.arange(40), 3)
    for tr, te in participant_folds(g, 5):
        assert not set(g[tr]) & set(g[te])


def test_motion_burst_rejected():
    rng = np.random.default_rng(0)
    n = 300 * FS
    calm = 1 + rng.normal(0, .005, n)
    f, flags = window_features(_ppg(300, rng), calm, np.full(n, 33.0))
    assert f is not None
    burst = calm.copy(); burst[5000:8000] += rng.normal(0, 1.5, 3000)
    ppg = _ppg(300, rng); ppg[5000:8000] += rng.normal(0, 3000, 3000)
    f, flags = window_features(ppg, burst, np.full(n, 33.0))
    assert f is None and "motion" in flags


def test_meal_rejected_windows_nan():
    rng = np.random.default_rng(1)
    sec = 600 + 7200; n = sec * FS
    acc = 1 + rng.normal(0, .005, n); acc[(600 + 300) * FS:(600 + 600) * FS] += rng.normal(0, 1, 300 * FS)
    out = meal_features(_ppg(sec, rng), acc, np.full(n, 33.0))
    assert out["baseline_ok"] and len(out["windows"]) == 24 and out["rejected"] == 1
    assert np.isnan(out["windows"][1]["ppg_amp"])


def test_benchmark_baseline_first():
    rng = np.random.default_rng(2)
    n = 120; g = np.repeat(np.arange(40), 3)
    C = rng.normal(size=(n, 4)); y = (C[:, 0] + rng.normal(0, 1, n) > 0).astype(int)
    out = benchmark(C, rng.normal(size=(n, 5)), y, g)
    v = out.value
    assert v["auc_clinical"] > 0.6 and abs(v["delta_auc"] - (v["auc_clinical_plus_wearable"] - v["auc_clinical"])) < 1e-12
    assert "research_only" in out.quality_flags
