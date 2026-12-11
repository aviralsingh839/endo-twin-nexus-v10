import numpy as np
from extensions.thermograd import assess, compensate, shift_logbf
from extensions.core.contract import assert_safe_wording


def _cycle(rng, shift, n=28, w=200, hot=False):
    nights, amb_med = [], []
    lut = rng.integers(8, 19)
    for i in range(n):
        base = (34.5 if hot else rng.uniform(20, 30)) + rng.normal(0, 0.5)
        amb = base + np.linspace(0, rng.uniform(-3, 3), w) + rng.normal(0, 0.2, w)
        sk = 33.0 + 0.3 * (shift and i >= n - lut) + 0.25 * (amb - 25) + rng.normal(0, 0.03, w) + rng.normal(0, 0.08)
        nights.append({"t_skin": sk, "ambient": amb, "motion": np.zeros(w)}); amb_med.append(np.median(amb))
    return nights, np.array(amb_med)


def _auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None]).sum() + 0.5 * (pos[:, None] == neg[None]).sum()) / (len(pos) * len(neg)))


def test_auc_and_slope_reduction():
    rng = np.random.default_rng(0)
    pos, neg, red = [], [], []
    for k in range(400):
        nights, am = _cycle(rng, shift=k % 2 == 0)
        z, _ = compensate(nights)
        raw = np.array([np.median(n["t_skin"]) for n in nights])
        (pos if k % 2 == 0 else neg).append(shift_logbf(z))
        red.append(1 - abs(np.polyfit(am, z, 1)[0]) / abs(np.polyfit(am, raw, 1)[0]))
    assert _auc(pos, neg) >= 0.90
    assert np.median(red) >= 0.70


def test_abstains_when_hot():
    out = assess(_cycle(np.random.default_rng(1), True, hot=True)[0])
    assert out.value["status"] == "abstain" and "ambient_too_hot" in out.quality_flags
    assert "normal" not in out.message.lower() and "no_shift" not in out.value["status"]


def test_wording_and_status():
    out = assess(_cycle(np.random.default_rng(2), True)[0])
    assert out.value["status"] in {"shift_likely", "no_shift_seen", "uncertain"}
    assert_safe_wording(out.message)
