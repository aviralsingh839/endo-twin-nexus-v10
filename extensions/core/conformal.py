"""Mondrian (group-conditional) split-conformal classification with safe abstention."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Hashable, Sequence

import numpy as np

GROUP_KEYS = ("ambient_band", "skin_tone", "bmi_band")


def is_abstain(pred_set: Sequence, n_labels: int | None = None) -> bool:
    """Abstain = empty set or more than one label. Abstain must never mean 'normal'."""
    return len(pred_set) == 0 or len(pred_set) > 1


def group_key(subgroup: dict) -> tuple:
    return tuple(subgroup.get(k, "unknown") for k in GROUP_KEYS)


class MondrianConformal:
    """LAC score s = 1 - p(true label), quantile per subgroup cell.

    Cells with < min_n calibration samples get qhat = 1.0 → full label set → abstain.
    """

    def __init__(self, labels: Sequence[Hashable], alpha: float = 0.1, min_n: int = 30,
                 calibration_version: str = "v0"):
        self.labels = list(labels)
        self.alpha = alpha
        self.min_n = min_n
        self.calibration_version = calibration_version
        self._scores: dict[tuple, list[float]] = defaultdict(list)
        self.qhat: dict[tuple, float] = {}

    def fit(self, probs: np.ndarray, y: Sequence, subgroups: Sequence[dict]) -> "MondrianConformal":
        probs = np.asarray(probs, float)
        idx = {l: i for i, l in enumerate(self.labels)}
        for p, yi, g in zip(probs, y, subgroups):
            self._scores[group_key(g)].append(1.0 - float(p[idx[yi]]))
        for k, s in self._scores.items():
            n = len(s)
            if n < self.min_n:
                self.qhat[k] = 1.0
            else:
                level = min(1.0, math.ceil((n + 1) * (1 - self.alpha)) / n)
                self.qhat[k] = float(np.quantile(s, level, method="higher"))
        return self

    def cell_n(self, subgroup: dict) -> int:
        return len(self._scores.get(group_key(subgroup), []))

    def predict_set(self, p: Sequence[float], subgroup: dict) -> list:
        q = self.qhat.get(group_key(subgroup), 1.0)  # unseen cell → abstain
        if q >= 1.0:
            return list(self.labels)
        return [l for l, pi in zip(self.labels, p) if 1.0 - pi <= q]
