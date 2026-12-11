"""100 Hz PPG + IMU + skin-temp features: 10-min pre-meal baseline, 120-min post-meal 5-min windows."""
from __future__ import annotations

import numpy as np
from scipy.signal import find_peaks

from ..core import QualityGate

FS = 100
WIN_S = 300
PRE_S, POST_S = 600, 7200
FEATS = ("ppg_amp", "perfusion_index", "sdppg_ba", "rmssd_ms", "temp_slope")


def window_features(ppg, accel_mag, temp, gate: QualityGate | None = None) -> tuple[dict | None, list[str]]:
    """Features for one window, or (None, flags) when the quality gate rejects it."""
    gate = gate or QualityGate()
    ppg = np.asarray(ppg, float)
    flags = gate.flags(accel_mag=accel_mag, ppg=ppg)
    if gate.forces_abstain(flags):
        return None, flags
    ac = ppg - np.mean(ppg)
    amp = float(np.percentile(ppg, 95) - np.percentile(ppg, 5))
    pi = amp / max(abs(float(np.mean(ppg))), 1e-9)
    peaks, _ = find_peaks(ac, distance=int(0.33 * FS), prominence=0.3 * amp)
    ibi = np.diff(peaks) / FS * 1000.0
    ibi = ibi[(ibi > 300) & (ibi < 2000)]
    if len(ibi) < 3:
        return None, flags + ["too_few_beats"]
    rmssd = float(np.sqrt(np.mean(np.diff(ibi) ** 2)))
    d2 = np.gradient(np.gradient(ac))
    sdppg = float(np.min(d2) / max(np.max(d2), 1e-9))  # b/a-like ratio
    t = np.asarray(temp, float)
    slope = float(np.polyfit(np.arange(len(t)) / FS / 60.0, t, 1)[0]) if len(t) > 1 else 0.0  # C/min
    return dict(zip(FEATS, (amp, pi, sdppg, rmssd, slope))), flags


def meal_features(ppg, accel_mag, temp) -> dict:
    """Baseline-normalized post-meal window features. Rejected windows are NaN (never imputed)."""
    w = WIN_S * FS
    ppg, acc, tmp = (np.asarray(x, float) for x in (ppg, accel_mag, temp))
    n_pre = PRE_S * FS
    pre = [window_features(ppg[i:i + w], acc[i:i + w], tmp[i:i + w])[0] for i in range(0, n_pre, w)]
    pre = [p for p in pre if p]
    out = {"windows": [], "rejected": 0, "baseline_ok": bool(pre)}
    base = {k: float(np.median([p[k] for p in pre])) for k in FEATS} if pre else None
    for i in range(n_pre, min(len(ppg), n_pre + POST_S * FS) - w + 1, w):
        f, flags = window_features(ppg[i:i + w], acc[i:i + w], tmp[i:i + w])
        if f is None or base is None:
            out["rejected"] += 1
            out["windows"].append({k: float("nan") for k in FEATS} | {"flags": flags})
            continue
        norm = {k: (f[k] - base[k]) if k == "temp_slope" else f[k] / base[k] if base[k] else float("nan")
                for k in FEATS}
        out["windows"].append(norm | {"flags": flags})
    return out
