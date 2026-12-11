"""Nightly-stream therapy response tracker.

BOCPD (Adams & MacKay 2007) with Normal-Inverse-Gamma / Student-t predictive on
baseline-standardised values, plus a therapy-anchored exponential fit
y(t) = y0 + Delta * (1 - exp(-(t - t0)/tau)). Output is a trend status only.
"""
from __future__ import annotations

import math

import numpy as np

from extensions.core import ExtensionOutput, FrozenBaseline, Provenance

MODEL_VERSION = "therapytwin-0.1"
MIN_PRE = 14
MAX_MISSING = 0.30


def _t_logpdf(x, mu, kappa, alpha, beta):
    df = 2 * alpha
    scale2 = beta * (kappa + 1) / (alpha * kappa)
    z2 = (x - mu) ** 2 / scale2
    lg = np.vectorize(math.lgamma)
    return (lg((df + 1) / 2) - lg(df / 2) - 0.5 * np.log(df * math.pi * scale2)
            - (df + 1) / 2 * np.log1p(z2 / df))


def bocpd_recent_change(z, hazard=1 / 60, window=7, r_max=200,
                        prior=(0.0, 1.0, 2.0, 2.0)):
    """Return per-night P(changepoint within last `window` nights). NaN nights carry forward."""
    mu0, k0, a0, b0 = prior
    R = np.array([1.0])
    mu, ka, al, be = (np.array([v]) for v in prior)
    out = np.full(len(z), np.nan)
    p_last = 0.0
    for t, x in enumerate(z):
        if x is None or not np.isfinite(x):
            out[t] = p_last
            continue
        pred = np.exp(_t_logpdf(x, mu, ka, al, be))
        growth = R * pred * (1 - hazard)
        cp = (R * pred * hazard).sum()
        R = np.concatenate(([cp], growth))
        R /= R.sum()
        be = np.concatenate(([b0], be + ka * (x - mu) ** 2 / (2 * (ka + 1))))
        mu = np.concatenate(([mu0], (ka * mu + x) / (ka + 1)))
        ka = np.concatenate(([k0], ka + 1))
        al = np.concatenate(([a0], al + 0.5))
        if len(R) > r_max:
            R, mu, ka, al, be = (v[:r_max] for v in (R, mu, ka, al, be))
            R /= R.sum()
        p_last = float(R[:window + 1].sum())
        out[t] = p_last
    return out


def fit_response(t, y, t0, y0, taus=(5, 7, 10, 14, 21)):
    """Least-squares Delta over a small tau grid. Returns (delta, se, tau)."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    m = (t >= t0) & np.isfinite(y)
    if m.sum() < 3:
        return float("nan"), float("nan"), float("nan")
    best = None
    for tau in taus:
        g = 1 - np.exp(-(t[m] - t0) / tau)
        gg = float(g @ g)
        if gg == 0:
            continue
        d = float(g @ (y[m] - y0)) / gg
        rss = float(((y[m] - y0 - d * g) ** 2).sum())
        if best is None or rss < best[0]:
            se = math.sqrt(rss / max(m.sum() - 1, 1) / gg)
            best = (rss, d, se, tau)
    return (best[1], best[2], best[3]) if best else (float("nan"),) * 3


def assess(values, t0, threshold=0.5, hazard=1 / 60, lab_reminder_day=None,
           channel="resting_hr"):
    """values: nightly series (NaN/None = missing), index = night; t0 = therapy-start night."""
    y = np.array([np.nan if v is None else float(v) for v in values])
    pre, post = y[:t0], y[t0:]
    flags = []
    inputs = {"channel": channel, "nights": int(len(y)), "t0": int(t0)}
    n_pre = int(np.isfinite(pre).sum())
    miss = 1 - np.isfinite(post).mean() if len(post) else 1.0
    if n_pre < MIN_PRE:
        flags.append("insufficient_pre_baseline")
    if miss > MAX_MISSING:
        flags.append("too_much_missing")
    if flags:
        return ExtensionOutput("insufficient_data", None, flags,
                               Provenance(MODEL_VERSION, inputs))
    base = FrozenBaseline.from_values(pre[np.isfinite(pre)], MIN_PRE)
    z = (y - base.mean) / (base.std or 1.0)
    p = bocpd_recent_change(z, hazard=hazard)
    alarm_idx = [i for i in range(t0, len(y)) if p[i] > threshold]
    delta, se, tau = fit_response(np.arange(len(y)), y, t0, base.mean)
    responding = bool(alarm_idx) and np.isfinite(se) and abs(delta) > 2 * se
    status = "responding" if responding else "not_responding"
    msg = "research/wellness trend - discuss with clinician"
    if lab_reminder_day is not None:
        msg += f"; clinician-planned lab check on day {int(lab_reminder_day)}"
    value = {"status": status, "p_recent_change": float(p[-1]),
             "first_alarm_night": alarm_idx[0] if alarm_idx else None,
             "delta": delta, "tau_days": tau}
    ci = (delta - 2 * se, delta + 2 * se) if np.isfinite(se) else None
    return ExtensionOutput(value, ci, ["ok"],
                           Provenance(MODEL_VERSION, inputs, "frozen_baseline"), message=msg)
