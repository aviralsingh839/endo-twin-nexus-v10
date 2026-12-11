import math
import numpy as np
import pytest

from extensions import enabled
from extensions.core import (EWWelford, ExtensionOutput, FrozenBaseline, MondrianConformal,
                             Provenance, QualityGate, assert_safe_wording, is_abstain)
from extensions.core.event_store import EventStore


def test_flag(monkeypatch):
    monkeypatch.delenv("ENDO_EXT", raising=False)
    assert not enabled()
    monkeypatch.setenv("ENDO_EXT", "1")
    assert enabled()


def test_contract_and_wording():
    o = ExtensionOutput(0.4, [0.3, 0.5], ["ok"], Provenance("m-1", {"x": 1}))
    assert set(o.to_dict()) >= {"value", "uncertainty_set", "quality_flags", "provenance", "timestamp"}
    with pytest.raises(ValueError):
        assert_safe_wording("Your diagnosis is PCOS")
    with pytest.raises(ValueError):
        ExtensionOutput(1, None, ["ok"], Provenance("m", {}), message="core temperature high")


def test_ewwelford_exact_then_ewma():
    rng = np.random.default_rng(0)
    xs = rng.normal(5, 2, 15)
    ew = EWWelford(0.05)
    for x in xs:
        ew.update(x)
    assert math.isclose(ew.mean, xs.mean(), rel_tol=1e-9)
    assert math.isclose(ew.var, xs.var(), rel_tol=1e-9)
    ew.update(float("nan"))
    assert ew.n == 15
    for _ in range(200):
        ew.update(10.0)
    assert abs(ew.mean - 10) < 0.01  # adaptive tracks shift…


def test_frozen_does_not_absorb_shift():
    fb = FrozenBaseline.from_values([60.0 + 0.1 * i for i in range(14)])
    assert fb.z(70) > 10  # …frozen still sees it
    with pytest.raises(ValueError, match="insufficient_data"):
        FrozenBaseline.from_values([1.0] * 13)


def _calib(n, g, seed=1):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    p1 = np.clip(np.where(y == 1, 0.8, 0.2) + rng.normal(0, 0.1, n), 0.01, 0.99)
    return np.c_[1 - p1, p1], y, [g] * n


def test_mondrian_coverage_and_abstain():
    big, small = {"ambient_band": "<=28"}, {"ambient_band": ">28"}
    pb, yb, gb = _calib(500, big)
    ps, ys, gs = _calib(10, small)
    mc = MondrianConformal([0, 1], alpha=0.1).fit(np.r_[pb, ps], np.r_[yb, ys], gb + gs)
    pt, yt, _ = _calib(2000, big, seed=7)
    cov = np.mean([y in mc.predict_set(p, big) for p, y in zip(pt, yt)])
    assert cov >= 0.87  # 1-alpha=0.9 minus finite-sample slack
    assert is_abstain(mc.predict_set([0.9, 0.1], small))          # thin cell
    assert is_abstain(mc.predict_set([0.9, 0.1], {"skin_tone": "VI"}))  # unseen cell
    assert is_abstain([]) and not is_abstain([1])


def test_quality_gate():
    qg = QualityGate()
    assert qg.flags(accel_mag=[1, 1.0, 1.0], ppg=np.sin(np.linspace(0, 20, 200)) * 500, ambient=[25, 25.2]) == ["ok"]
    f = qg.flags(accel_mag=[1, 1.5, 0.6], ambient=[25, 34])
    assert {"motion", "ambient_step", "ambient_extreme"} <= set(f) and qg.forces_abstain(f)


def test_event_store_chain_idempotent_isolated(tmp_path):
    s = EventStore(tmp_path / "e.db", EventStore.new_key())
    a = s.append("P1", "med", {"drug": "levothyroxine"})
    assert s.append("P1", "med", {"drug": "x"}, event_id=a) == a
    s.append("P2", "med", {"drug": "metformin"})
    assert len(s.events("P1")) == 1 and s.events("P1")[0]["data"]["drug"] == "levothyroxine"
    assert s.verify_chain()
    s.db.execute("UPDATE events SET kind='tampered' WHERE seq=1"); s.db.commit()
    assert not s.verify_chain()
    s.close()


def test_fhir_adapter_marks_abstain():
    from extensions.core.fhir_adapter import to_fhir_observation
    o = ExtensionOutput(0.5, [0, 1], ["ok"], Provenance("m-1", {}))
    obs = to_fhir_observation("P1", "x", "test index", o, abstained=True)
    assert obs["interpretation"][0]["coding"][0]["code"] == "IND"
