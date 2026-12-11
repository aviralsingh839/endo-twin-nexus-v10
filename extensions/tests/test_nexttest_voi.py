import json

import numpy as np
import pytest

from extensions.core import assert_safe_wording
from extensions.nexttest_voi import LabTest, evoi, load_prices, prior_from_set, rank, recommend, simulate_cost

LABELS = ["pcos", "thyroid", "other"]
TESTS = [
    LabTest("AMH", (0.85, 0.15, 0.10)),
    LabTest("TSH", (0.10, 0.90, 0.08)),
    LabTest("total_testosterone", (0.70, 0.20, 0.15)),
    LabTest("prolactin", (0.30, 0.35, 0.20)),
    LabTest("HbA1c", (0.40, 0.25, 0.30)),
]
PRICES = {"AMH": 900, "TSH": 300, "total_testosterone": 800, "prolactin": 700, "HbA1c": 500}


def test_prior_from_set():
    p = prior_from_set({"pcos"}, LABELS, 0.05)
    assert p.sum() == pytest.approx(1) and p[0] == pytest.approx(0.95)
    assert np.allclose(prior_from_set(set(LABELS), LABELS), 1 / 3)  # abstain -> uniform
    assert np.allclose(prior_from_set(set(), LABELS), 1 / 3)


def test_evoi_nonneg_and_uninformative_zero():
    rng = np.random.default_rng(0)
    for _ in range(200):
        prior = rng.dirichlet(np.ones(3))
        for t in TESTS:
            assert evoi(prior, t) >= 0
    assert evoi(np.full(3, 1 / 3), LabTest("flat", (0.4, 0.4, 0.4))) == 0.0


def test_cost_reduction_vs_fixed_panel():
    rng = np.random.default_rng(1)
    fixed = sum(PRICES.values())
    sets = [{"pcos", "thyroid"}, {"pcos", "other"}, set(LABELS), {"thyroid"}]
    costs = []
    for i in range(600):
        s = sets[i % len(sets)]
        prior = prior_from_set(s, LABELS)
        truth = int(rng.choice(3, p=prior))
        costs.append(simulate_cost(prior, TESTS, PRICES, truth, rng)[0])
    assert np.mean(costs) <= 0.8 * fixed


def test_top1_stability_under_price_perturbation():
    rng = np.random.default_rng(2)
    prior = prior_from_set(set(LABELS), LABELS)
    base = rank(prior, TESTS, PRICES)[0][0]
    same = sum(
        rank(prior, TESTS, {k: v * rng.uniform(0.8, 1.2) for k, v in PRICES.items()})[0][0] == base
        for _ in range(300)
    )
    assert same / 300 >= 0.8


def test_recommend_and_price_template(tmp_path):
    out = recommend({"pcos", "thyroid"}, LABELS, TESTS, PRICES)
    assert out.value and out.value[0]["evoi"] > 0
    assert_safe_wording(out.message)
    with pytest.raises(ValueError, match="price_placeholder"):
        load_prices("extensions/nexttest_voi/lab_prices.template.json")
    f = tmp_path / "p.json"
    f.write_text(json.dumps({"prices": {"TSH": 300}}))
    assert load_prices(f) == {"TSH": 300.0}
