"""Signal quality flags: motion, sensor contact, ambient step change, extreme ambient."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class QualityGate:
    motion_g_std: float = 0.05        # accel magnitude std (g) above which window is 'motion'
    contact_min_ppg_ac: float = 50.0  # PPG AC amplitude (raw counts) below which 'poor_contact'
    ambient_step_c: float = 2.0       # ambient jump within window (°C) → 'ambient_step'
    ambient_abstain_c: float = 33.0   # ambient above this → 'ambient_extreme' (forces abstain)

    def flags(self, accel_mag=None, ppg=None, ambient=None) -> list[str]:
        out: list[str] = []
        if accel_mag is not None and len(accel_mag) > 1 and float(np.nanstd(accel_mag)) > self.motion_g_std:
            out.append("motion")
        if ppg is not None and len(ppg) > 1:
            a = np.asarray(ppg, float)
            if float(np.nanpercentile(a, 95) - np.nanpercentile(a, 5)) < self.contact_min_ppg_ac:
                out.append("poor_contact")
        if ambient is not None and len(ambient) > 0:
            a = np.asarray(ambient, float)
            if len(a) > 1 and float(np.nanmax(np.abs(np.diff(a)))) > self.ambient_step_c:
                out.append("ambient_step")
            if float(np.nanmax(a)) > self.ambient_abstain_c:
                out.append("ambient_extreme")
        if not out:
            out.append("ok")
        return out

    @staticmethod
    def forces_abstain(flags: list[str]) -> bool:
        return any(f in flags for f in ("ambient_extreme", "poor_contact", "motion"))
