"""Dual baselines: adaptive EW-Welford + frozen pre-event snapshot."""
from __future__ import annotations

import math
from dataclasses import dataclass


class EWWelford:
    """Exact running mean/var (1/n) while n < 1/alpha, then exponentially weighted."""

    def __init__(self, alpha: float = 0.05):
        if not 0 < alpha < 1:
            raise ValueError("alpha must be in (0,1)")
        self.alpha = alpha
        self.n = 0
        self.mean = 0.0
        self.var = 0.0

    def update(self, x: float) -> None:
        if x is None or not math.isfinite(x):
            return  # missing data never moves the baseline
        self.n += 1
        w = max(1.0 / self.n, self.alpha)
        d = x - self.mean
        self.mean += w * d
        # West/Finch incremental weighted variance (equals Welford population var when w=1/n)
        self.var = (1 - w) * (self.var + w * d * d)

    @property
    def std(self) -> float:
        return math.sqrt(self.var)

    def z(self, x: float) -> float:
        return float("nan") if self.n < 2 or self.std == 0 else (x - self.mean) / self.std


@dataclass(frozen=True)
class FrozenBaseline:
    """Immutable pre-event snapshot so adaptive baselines can't absorb a real shift."""
    mean: float
    var: float
    n: int
    label: str = "pre_event"

    @classmethod
    def from_values(cls, values, min_n: int = 14, label: str = "pre_event") -> "FrozenBaseline":
        v = [float(x) for x in values if x is not None and math.isfinite(x)]
        if len(v) < min_n:
            raise ValueError(f"insufficient_data: need >= {min_n} valid values, got {len(v)}")
        m = sum(v) / len(v)
        var = sum((x - m) ** 2 for x in v) / (len(v) - 1)
        return cls(m, var, len(v), label)

    @classmethod
    def from_ew(cls, ew: EWWelford, label: str = "pre_event") -> "FrozenBaseline":
        return cls(ew.mean, ew.var, ew.n, label)

    @property
    def std(self) -> float:
        return math.sqrt(self.var)

    def z(self, x: float) -> float:
        return float("nan") if self.std == 0 else (x - self.mean) / self.std
