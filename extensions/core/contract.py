"""Standard output schema every extension module returns."""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

# Phrases extensions must never emit (clinical-honesty rule).
FORBIDDEN_PHRASES = ("diagnosis", "diagnosed", "core temperature", "dose recommendation",
                     "increase your dose", "decrease your dose", "you are normal", "you have ")


def assert_safe_wording(text: str) -> str:
    low = text.lower()
    for p in FORBIDDEN_PHRASES:
        if p in low:
            raise ValueError(f"Unsafe wording {p!r} in output text: {text!r}")
    return text


@dataclass(frozen=True)
class Provenance:
    model_version: str
    inputs: dict[str, Any]
    calibration_version: str = "uncalibrated"


@dataclass(frozen=True)
class ExtensionOutput:
    value: Any
    uncertainty_set: list[Any] | tuple[float, float] | None
    quality_flags: list[str]
    provenance: Provenance
    message: str = "research/wellness trend - discuss with clinician"
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self):
        if not isinstance(self.quality_flags, list) or not all(isinstance(f, str) for f in self.quality_flags):
            raise TypeError("quality_flags must be list[str]")
        if not isinstance(self.provenance, Provenance):
            raise TypeError("provenance must be Provenance")
        if not re.match(r"^\S+$", self.provenance.model_version):
            raise ValueError("model_version must be a non-empty token")
        assert_safe_wording(self.message)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
