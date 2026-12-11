"""Ambient-compensated thermal index + luteal-shift Bayes factor. Research/wellness trend only."""
from __future__ import annotations

import numpy as np

from extensions.core import ExtensionOutput, Provenance

MODEL_VERSION = "thermograd-0.1"
AMBIENT_ABSTAIN_C = 33.0


def _steady(t_skin, motion, dt_thresh, motion_thresh):
    d = np.abs(np.diff(t_skin, prepend=t_skin[0]))
    return (d < dt_thresh) & (motion < motion_thresh)


def compensate(nights, ref_ambient=25.0, lam=1.0, dt_thresh=0.05, motion_thresh=0.1):
    """nights: list of dicts with arrays t_skin, ambient, motion (per 30 s window).
    Fits skin~ambient slope from within-night variation (night fixed effects, ridge),
    returns (nightly median thermal index, slope)."""
    xs, ys, keep = [], [], []
    for n in nights:
        ts, am, mo = (np.asarray(n[k], float) for k in ("t_skin", "ambient", "motion"))
        m = _steady(ts, mo, dt_thresh, motion_thresh) & np.isfinite(ts) & np.isfinite(am)
        keep.append(m)
        if m.sum() >= 3:
            xs.append(am[m] - am[m].mean()); ys.append(ts[m] - ts[m].mean())
    x, y = (np.concatenate(xs), np.concatenate(ys)) if xs else (np.zeros(1), np.zeros(1))
    slope = float(x @ y / (x @ x + lam))
    idx = []
    for n, m in zip(nights, keep):
        ts, am = np.asarray(n["t_skin"], float), np.asarray(n["ambient"], float)
        idx.append(float(np.median(ts[m] - slope * (am[m] - ref_ambient))) if m.sum() >= 3 else np.nan)
    return np.array(idx), slope


def shift_logbf(z, d0=0.3, s=0.15, m_range=range(8, 19), n_ref=None):
    """log Bayes factor: shift ~N(d0,s^2) over last m nights (m uniform) vs no shift."""
    z = np.asarray(z, float); z = z[np.isfinite(z)]
    lbfs = []
    for m in m_range:
        ref = z[:-m] if n_ref is None else z[:n_ref]
        if len(ref) < 5 or len(z) <= m:
            continue
        sig = max(np.std(ref, ddof=1), 1e-3)
        diff, v0 = z[-m:].mean() - ref.mean(), sig**2 * (1 / m + 1 / len(ref))
        v1 = v0 + s**2
        lbfs.append(-0.5 * (np.log(v1 / v0) + (diff - d0)**2 / v1 - diff**2 / v0))
    if not lbfs:
        return np.nan
    a = np.array(lbfs)
    return float(a.max() + np.log(np.mean(np.exp(a - a.max()))))


def assess(nights, threshold=1.0):
    amb = [float(np.nanmedian(n["ambient"])) for n in nights]
    hot = [a for a in amb if a > AMBIENT_ABSTAIN_C]
    prov = Provenance(MODEL_VERSION, {"nights": len(nights)}, "within_night_ridge")
    if hot or len(nights) < 13:
        flags = (["ambient_too_hot"] if hot else []) + (["insufficient_nights"] if len(nights) < 13 else [])
        return ExtensionOutput({"status": "abstain", "log_bf": None}, None, flags, prov,
                               "abstain - cannot assess; this is not a reassurance")
    z, slope = compensate(nights)
    lbf = shift_logbf(z)
    band = "ambient_gt_28" if np.median(amb) > 28 else "ambient_le_28"
    status = "shift_likely" if lbf > threshold else ("no_shift_seen" if lbf < -threshold else "uncertain")
    return ExtensionOutput({"status": status, "log_bf": lbf, "ambient_slope": slope}, None, [band], prov,
                           f"skin-temperature trend: {status.replace('_', ' ')} (research/wellness trend - discuss with clinician)")
