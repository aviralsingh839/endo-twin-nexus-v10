"""EVOI (0-1 loss) ranking of lab tests. Research support only; clinician decides."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from extensions.core import ExtensionOutput, Provenance, assert_safe_wording

MODEL_VERSION = "nexttest_voi-0.1"


@dataclass(frozen=True)
class LabTest:
    name: str
    p_pos: tuple[float, ...]  # P(positive | hypothesis), aligned with labels


def prior_from_set(pred_set, labels, eps: float = 0.05) -> np.ndarray:
    """(1-eps) spread over the conformal set, eps over the rest. Abstain/full set -> uniform."""
    inside = [l for l in labels if l in set(pred_set or ())]
    k, n = len(inside), len(labels)
    if k == 0 or k == n:
        return np.full(n, 1.0 / n)
    return np.array([(1 - eps) / k if l in inside else eps / (n - k) for l in labels])


def _posterior(prior, test: LabTest, positive: bool):
    lik = np.asarray(test.p_pos, float)
    lik = lik if positive else 1.0 - lik
    joint = prior * lik
    z = joint.sum()
    return (joint / z if z > 0 else prior), z


def evoi(prior, test: LabTest) -> float:
    """E[max posterior] - max prior. >=0 by convexity; 0 for uninformative tests."""
    prior = np.asarray(prior, float)
    v = sum(pr * post.max() for post, pr in (_posterior(prior, test, r) for r in (True, False)))
    gain = v - prior.max()
    return float(gain) if gain > 1e-12 else 0.0


def load_prices(path) -> dict[str, float]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    prices = data.get("prices", {})
    bad = [k for k, v in prices.items() if not isinstance(v, (int, float)) or v <= 0]
    if bad:
        raise ValueError(f"price_placeholder: set prices for {bad}")
    return {k: float(v) for k, v in prices.items()}


def rank(prior, tests, prices) -> list[tuple[str, float, float]]:
    """[(name, evoi, evoi_per_price)] sorted best first; tests without a price are skipped."""
    out = [(t.name, evoi(prior, t)) for t in tests if t.name in prices and prices[t.name] > 0]
    return sorted(((n, e, e / prices[n]) for n, e in out), key=lambda x: (-x[2], x[0]))


def recommend(pred_set, labels, tests, prices, eps: float = 0.05) -> ExtensionOutput:
    prior = prior_from_set(pred_set, labels, eps)
    ranked = [r for r in rank(prior, tests, prices) if r[1] > 0]
    msg = assert_safe_wording("research/wellness support - suggested tests to discuss with clinician")
    return ExtensionOutput(
        value=[{"test": n, "evoi": round(e, 4), "evoi_per_price": e / prices[n]} for n, e, _ in ranked],
        uncertainty_set=list(pred_set or []),
        quality_flags=["ok"] if ranked else ["no_informative_test"],
        provenance=Provenance(MODEL_VERSION, {"labels": list(labels), "eps": eps}),
        message=msg,
    )


def simulate_cost(prior, tests, prices, true_idx: int, rng, stop: float = 0.9):
    """Sequential greedy EVOI/price policy until max posterior >= stop. Returns (cost, posterior)."""
    post = np.asarray(prior, float)
    left = list(tests)
    cost = 0.0
    while post.max() < stop and left:
        best = rank(post, left, prices)
        if not best or best[0][1] <= 0:
            break
        t = next(x for x in left if x.name == best[0][0])
        left.remove(t)
        cost += prices[t.name]
        post, _ = _posterior(post, t, bool(rng.random() < t.p_pos[true_idx]))
    return cost, post
