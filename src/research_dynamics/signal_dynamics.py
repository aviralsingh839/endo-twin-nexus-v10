"""Consolidated V11 Signal & Recovery Dynamics (echo, sync, dynamics, telemetry).

Experimental physiological signal analysis. Units: seconds, native measurement units.
No disease labels or clinical diagnosis.
"""
from __future__ import annotations

import math
import numpy as np
from scipy.optimize import least_squares
from scipy.signal import coherence


# ---------------------------------------------------------------------------
# Telemetry Channel Selection (formerly telemetry.py)
# ---------------------------------------------------------------------------

def measured_features(row):
    """Select only supported physiological channels from fresh processor output."""
    channels = row.get("available_channels", {})
    candidates = {}
    if channels.get("ppg") and float(row.get("ppg_quality") or 0) >= 0.5:
        candidates.update(hr_bpm=row.get("hr_bpm"), rmssd_ms=row.get("rmssd_ms"))
    if channels.get("skin_temperature") and row.get("temperature_provenance") == "SKIN_SENSOR":
        candidates["skin_temp_c"] = row.get("skin_temp_c")
    if channels.get("gsr"):
        candidates["gsr_tonic"] = row.get("gsr_tonic")
    limits = {
        "hr_bpm": (35, 210),
        "rmssd_ms": (0.01, 500),
        "skin_temp_c": (25, 42),
        "gsr_tonic": (0, 10000),
    }
    return {
        k: float(v)
        for k, v in candidates.items()
        if isinstance(v, (int, float)) and math.isfinite(v) and limits[k][0] <= v <= limits[k][1]
    }


# ---------------------------------------------------------------------------
# ENDO-ECHO: Recovery Estimation (formerly echo.py)
# ---------------------------------------------------------------------------

def fit_recovery(t, y, baseline, min_points=20):
    """Fit single-exponential recovery curve for explicitly annotated events; no disease inference."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    if t.ndim != 1 or t.shape != y.shape or not np.isfinite(baseline):
        raise ValueError("Invalid time series or baseline")
    good = np.isfinite(t) & np.isfinite(y)
    t, y = t[good], y[good]
    if len(t) < min_points or np.any(np.diff(t) <= 0):
        raise ValueError("Insufficient or non-monotonic observations")
    t = t - t[0]
    dt = float(np.median(np.diff(t)))
    duration = float(t[-1])
    if duration < 10 or np.max(np.diff(t)) > 3 * dt:
        raise ValueError("Insufficient duration or discontinuous sampling")
    scale = max(float(np.median(np.abs(np.diff(y)))) * 1.4826, 1e-8)
    if np.ptp(y) < 4 * scale:
        raise ValueError("Recovery amplitude not distinguishable from variability")

    def residual(p):
        return baseline + p[0] * np.exp(-t / p[1]) - y

    res = least_squares(
        residual,
        [y[0] - baseline, duration / 4],
        bounds=([-np.inf, dt], [np.inf, duration * 2]),
        loss="soft_l1",
        f_scale=scale,
    )
    a, tau = map(float, res.x)
    fit = baseline + a * np.exp(-t / tau)
    r2 = 1 - float(np.sum((y - fit) ** 2)) / max(float(np.sum((y - y.mean()) ** 2)), 1e-12)
    if not res.success or r2 < 0.5 or duration < 2 * tau or tau <= 1.05 * dt:
        raise ValueError("Recovery not identifiable in recorded window")
    return dict(
        status="experimental",
        model="single_exponential_fixed_pre_event_baseline",
        baseline=float(baseline),
        amplitude=a,
        tau_s=tau,
        half_life_s=tau * np.log(2),
        auc_signed=a * tau * (1 - np.exp(-duration / tau)),
        r2=r2,
        residual_sd=float(np.std(y - fit)),
        observed_duration_s=duration,
        completeness=float(1 - np.exp(-duration / tau)),
        t=t.tolist(),
        observed=y.tolist(),
        fitted=fit.tolist(),
        uncertainty="not_estimated; serial dependence requires block bootstrap",
    )


def segment_annotated_event(t, y, event_end, baseline_start, baseline_end, recovery_end):
    """Segment an explicitly annotated event window and fit recovery."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    if not baseline_start < baseline_end <= event_end < recovery_end or t.shape != y.shape:
        raise ValueError("Invalid event boundaries")
    b = y[(t >= baseline_start) & (t < baseline_end) & np.isfinite(y)]
    if len(b) < 10:
        raise ValueError("Insufficient pre-event baseline")
    mask = (t >= event_end) & (t <= recovery_end)
    return fit_recovery(t[mask], y[mask], float(np.median(b)))


# ---------------------------------------------------------------------------
# ENDO-SYNC: Exploratory Cross-Signal Associations (formerly sync.py)
# ---------------------------------------------------------------------------

def lagged_correlation(x, y, dt, max_lag_s=10):
    """Exploratory lag-correlation search (not causal or significance tested)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if (
        x.ndim != 1
        or x.shape != y.shape
        or len(x) < 40
        or dt <= 0
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("Require aligned, regularly sampled finite observations (>=40)")
    k = min(int(max_lag_s / dt), len(x) // 4)
    if k < 0:
        raise ValueError("Invalid lag")
    rows = []
    for lag in range(-k, k + 1):
        a, b = (x[:-lag], y[lag:]) if lag > 0 else ((x[-lag:], y[:lag]) if lag < 0 else (x, y))
        if np.std(a) > 1e-12 and np.std(b) > 1e-12:
            rows.append((lag, float(np.corrcoef(a, b)[0, 1])))
    if not rows:
        raise ValueError("Constant signal")
    lag, r = max(rows, key=lambda z: abs(z[1]))
    return {
        "lag_s": lag * dt,
        "r": r,
        "convention": "positive means y follows x",
        "curve": [[l * dt, v] for l, v in rows],
        "status": "exploratory; lag search not significance tested",
    }


def spectral_coherence(x, y, fs, nperseg=64):
    """Exploratory Welch spectral coherence between two aligned nonconstant series."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if (
        fs <= 0
        or nperseg < 16
        or x.ndim != 1
        or x.shape != y.shape
        or len(x) < 4 * nperseg
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
        or min(np.std(x), np.std(y)) < 1e-12
    ):
        raise ValueError("Insufficient aligned nonconstant data for coherence")
    f, c = coherence(x, y, fs=fs, nperseg=nperseg)
    return {"frequency_hz": f.tolist(), "coherence": c.tolist(), "status": "exploratory"}


def desynchronization(current, baseline):
    """Mean absolute upper-triangle correlation difference (EDI primitive)."""
    a, b = np.asarray(current, float), np.asarray(baseline, float)
    if a.ndim != 2 or a.shape != b.shape or a.shape[0] != a.shape[1] or len(a) < 2:
        raise ValueError("Expected matching square correlation matrices")
    if not np.allclose(a, a.T, equal_nan=True) or not np.allclose(b, b.T, equal_nan=True):
        raise ValueError("Matrices must be symmetric")
    i, j = np.triu_indices(len(a), 1)
    av, bv = a[i, j], b[i, j]
    ok = np.isfinite(av) & np.isfinite(bv)
    if not np.any(ok) or np.any(np.abs(av[ok]) > 1) or np.any(np.abs(bv[ok]) > 1):
        raise ValueError("No valid correlation edges")
    return {
        "edi": float(np.mean(np.abs(av[ok] - bv[ok]))),
        "edges_used": int(ok.sum()),
        "edges_possible": len(ok),
        "status": "experimental; no diagnostic threshold",
    }


# ---------------------------------------------------------------------------
# Gap-Aware Alignment, Motion Detection, Bi-Exp Bootstrap & Network (formerly dynamics.py)
# ---------------------------------------------------------------------------

def align_series(series, step, max_gap=None):
    """Align multi-channel time series onto a uniform grid without interpolating across large gaps."""
    if not np.isfinite(step) or step <= 0 or len(series) < 2:
        raise ValueError("Need two channels and positive step")
    max_gap = 3 * step if max_gap is None else max_gap
    if not np.isfinite(max_gap) or max_gap < step:
        raise ValueError("Invalid gap bound")
    clean = {}
    for name, (t, y) in series.items():
        t, y = np.asarray(t, float), np.asarray(y, float)
        if t.ndim != 1 or t.shape != y.shape or len(t) < 2 or not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
            raise ValueError("Invalid timestamps")
        good = np.isfinite(y)
        t, y = t[good], y[good]
        if len(t) < 2:
            raise ValueError("Insufficient finite values")
        clean[name] = (t, y)
    start = max(t[0] for t, y in clean.values())
    end = min(t[-1] for t, y in clean.values())
    n = int(np.floor((end - start) / step)) + 1
    if not 2 <= n <= 100000:
        raise ValueError("Insufficient overlap or excessive grid")
    grid = start + np.arange(n) * step
    out = {}
    for name, (t, y) in clean.items():
        j = np.searchsorted(t, grid)
        j = np.clip(j, 1, len(t) - 1)
        v = np.interp(grid, t, y)
        exact = (np.abs(grid - t[j]) < 1e-7) | (np.abs(grid - t[j - 1]) < 1e-7)
        v[(t[j] - t[j - 1] > max_gap) & ~exact] = np.nan
        out[name] = v
    return grid, out


def detect_activity(t, xyz, threshold=0.12, min_active_s=3, quiet_s=5):
    """Acceleration in g. Detect motion bouts, not posture or disease; thresholds are engineering settings."""
    t = np.asarray(t, float)
    xyz = np.asarray(xyz, float)
    if (
        t.ndim != 1
        or xyz.shape != (len(t), 3)
        or len(t) < 5
        or not np.isfinite(t).all()
        or not np.isfinite(xyz).all()
        or np.any(np.diff(t) <= 0)
    ):
        raise ValueError("Invalid IMU samples")
    dt = np.median(np.diff(t))
    w = max(2, int(round(1 / dt)))
    norm = np.linalg.norm(xyz, axis=1)
    rms = np.array([np.std(norm[max(0, i - w + 1) : i + 1]) for i in range(len(t))])
    active = rms >= threshold
    rows = []
    start = None
    end = None
    for i, a in enumerate(active):
        if i and t[i] - t[i - 1] > 3 * dt:
            start = end = None
        if a:
            if start is None:
                start = i
            end = i
        elif start is not None and t[i] - t[end] >= quiet_s:
            if t[end] - t[start] >= min_active_s:
                rows.append(
                    {
                        "start": float(t[start]),
                        "end": float(t[end]),
                        "intensity_rms_g": float(np.mean(rms[start : end + 1])),
                        "kind": "motion_bout_candidate",
                    }
                )
            start = end = None
    return rows


def recovery_models(t, y, baseline, bootstrap=100, block_s=5, seed=42):
    """Single vs bi-exponential recovery comparison with moving-block residual bootstrap."""
    if not 0 <= bootstrap <= 1000 or block_s <= 0:
        raise ValueError("Invalid bootstrap settings")
    single = fit_recovery(t, y, baseline)
    t = np.array(single["t"])
    y = np.array(single["observed"])
    n = len(t)
    dt = np.median(np.diff(t))
    duration = t[-1]
    if n > 10000:
        raise ValueError("Too many samples; use justified resampling")

    def model(p):
        return baseline + p[0] * np.exp(-t / p[1]) + p[2] * np.exp(-t / p[3])

    def aicc(rss, k):
        return n * np.log(max(rss / n, 1e-20)) + 2 * k + 2 * k * (k + 1) / (n - k - 1)

    sf = np.array(single["fitted"])
    sa = aicc(np.sum((y - sf) ** 2), 2)
    a = single["amplitude"]
    tau = single["tau_s"]
    sign = 1 if a > 0 else -1
    lo = [0, dt, 0, dt] if sign > 0 else [-np.inf, dt, -np.inf, dt]
    hi = [np.inf, duration / 2, np.inf, duration / 2] if sign > 0 else [0, duration / 2, 0, duration / 2]
    result = least_squares(
        lambda p: model(p) - y,
        [a * 0.5, max(dt * 1.01, tau * 0.5), a * 0.5, min(duration / 2, tau * 1.5)],
        bounds=(lo, hi),
        max_nfev=500,
    )
    bf = model(result.x)
    ba = aicc(np.sum((y - bf) ** 2), 4)
    p = result.x
    ratio = max(p[1], p[3]) / min(p[1], p[3])
    stable = (
        result.success
        and ratio > 1.5
        and min(abs(p[0]), abs(p[2])) > 0.1 * abs(a)
        and np.linalg.cond(result.jac) < 1e6
    )
    selected = "bi_exponential" if stable and ba + 6 < sa else "single_exponential"
    residual = y - sf
    residual -= residual.mean()
    block = max(2, int(round(block_s / dt)))
    rng = np.random.default_rng(seed)
    taus = []
    if n >= 4 * block:
        for _ in range(bootstrap):
            starts = rng.integers(0, n - block + 1, size=int(np.ceil(n / block)))
            r = np.concatenate([residual[s : s + block] for s in starts])[:n]
            try:
                taus.append(fit_recovery(t, sf + r, baseline)["tau_s"])
            except ValueError:
                pass
    ci = np.quantile(taus, [0.025, 0.975]).tolist() if len(taus) >= max(20, 0.8 * bootstrap) else None
    single.update(
        uncertainty="conditional moving-block residual bootstrap; baseline uncertainty excluded",
        tau_ci95_s=ci,
        bootstrap_success=len(taus),
        bootstrap_requested=bootstrap,
        block_s=block * dt,
        model_selection=selected,
        aicc_single=float(sa),
        aicc_bi=float(ba),
        bi_identifiable=bool(stable),
        bi_parameters=([float(v) for v in p] if stable else None),
        bi_fitted=bf.tolist() if selected == "bi_exponential" else None,
    )
    return single


def network(series, step, max_lag_s=10, surrogates=99, seed=42):
    """Circular-shift null with max-lag search repeated; assumes stationary windows. BH adjusted p-values."""
    if not 19 <= surrogates <= 999 or len(series) > 8:
        raise ValueError("Invalid surrogate count or channel count")
    grid, aligned = align_series(series, step)
    names = list(aligned)
    edges = []
    rng = np.random.default_rng(seed)
    for i, x in enumerate(names):
        for y in names[i + 1 :]:
            a, b = aligned[x], aligned[y]
            valid = np.isfinite(a) & np.isfinite(b)
            runs = np.split(np.flatnonzero(valid), np.where(np.diff(np.flatnonzero(valid)) != 1)[0] + 1)
            ix = max(runs, key=len)
            if len(ix) < max(80, 4 * int(max_lag_s / step) + 4):
                continue
            a, b = a[ix], b[ix]
            try:
                obs = lagged_correlation(a, b, step, max_lag_s)
            except ValueError:
                continue
            margin = max(1, int(max_lag_s / step) + 1)
            shifts = rng.integers(margin, len(a) - margin, size=surrogates)
            null = [abs(lagged_correlation(a, np.roll(b, k), step, max_lag_s)["r"]) for k in shifts]
            p = (1 + sum(v >= abs(obs["r"]) for v in null)) / (surrogates + 1)
            edge = {
                "x": x,
                "y": y,
                "r": obs["r"],
                "lag_s": obs["lag_s"],
                "p_shift": p,
                "n": len(a),
                "start_s": float(grid[ix[0]]),
                "end_s": float(grid[ix[-1]]),
            }
            if len(a) >= 256:
                edge["coherence"] = spectral_coherence(a, b, 1 / step)
            edges.append(edge)
    if edges:
        order = np.argsort([e["p_shift"] for e in edges])
        q = 1.0
        for rank in range(len(edges), 0, -1):
            e = edges[order[rank - 1]]
            q = min(q, e["p_shift"] * len(edges) / rank)
            e["q_bh"] = q
    return {
        "nodes": names,
        "edges": edges,
        "status": "exploratory stationary-window associations; not causal; circular-shift null may fail for nonstationary signals",
    }


def weighted_edi(current, reference):
    """Sample-count weighted Endocrine Desynchronization Index (EDI) primitive."""
    def mapping(edges):
        return {tuple(sorted((e["x"], e["y"]))): e for e in edges}

    a, b = mapping(current), mapping(reference)
    vals = []
    weights = []
    for k in a.keys() & b.keys():
        x, y = a[k], b[k]
        r, s = float(x["r"]), float(y["r"])
        w = min(float(x["n"]), float(y["n"]))
        if np.isfinite([r, s, w]).all() and abs(r) <= 1 and abs(s) <= 1 and w > 0:
            vals.append(abs(r - s))
            weights.append(w)
    if not vals:
        raise ValueError("No comparable edges")
    return {
        "edi": float(np.average(vals, weights=weights)),
        "matched_edges": len(vals),
        "reference_edges": len(b),
        "weighting": "minimum paired sample count; not independent sample size",
        "status": "experimental",
    }


# ---------------------------------------------------------------------------
# V11 Final Engineering: Gap-Aware Precision, Clock Mapping, Wavelet & Motion
# ---------------------------------------------------------------------------

def recovery_precision(t, y, baseline, *, event_end=0.0, step=1.0, bootstrap=39, seed=42, block_s=6.0):
    """Wild time-block residual bootstrap for recovery tau with gap/coverage gates."""
    t, y = np.asarray(t, float) - event_end, np.asarray(y, float)
    b = np.atleast_1d(np.asarray(baseline, float))
    b = b[np.isfinite(b)]
    if t.ndim != 1 or t.shape != y.shape or not len(b) or step <= 0 or block_s <= 0:
        raise ValueError("Invalid input")
    keep = np.isfinite(t) & np.isfinite(y) & (t >= 0)
    t, y = t[keep], y[keep]
    if (
        len(t) < 20
        or np.any(np.diff(t) <= 0)
        or t[-1] < 20
        or t[0] > max(3, 3 * step)
        or len(t) / (1 + t[-1] / step) < 0.25
    ):
        raise ValueError("Insufficient event coverage")
    base = float(np.median(b))
    duration = float(t[-1])
    scale = max(float(np.median(np.abs(np.diff(y)))) / 0.954, 0.01)

    def fit(v, z):
        p = least_squares(
            lambda p: z + p[0] * np.exp(-t / p[1]) - v,
            [v[0] - z, max(step * 1.1, duration / 4)],
            bounds=([-np.inf, step], [np.inf, duration * 2]),
            loss="soft_l1",
            f_scale=scale,
            max_nfev=80,
        )
        a, tau = p.x
        f = z + a * np.exp(-t / tau)
        r2 = 1 - np.sum((v - f) ** 2) / max(np.sum((v - v.mean()) ** 2), 1e-12)
        if (
            not p.success
            or r2 < 0.5
            or duration < 1.75 * tau
            or abs(a) < 4 * scale
            or tau <= 1.05 * step
            or np.max(np.diff(t)) > max(8, 0.75 * tau)
            or np.linalg.cond(p.jac) > 1e4
        ):
            raise ValueError("Recovery unidentifiable")
        return float(a), float(tau), f, float(r2)

    a, tau, f, r2 = fit(y, base)
    r = y - f
    r -= np.median(r)
    rng = np.random.default_rng(seed)
    draws = []
    block = np.floor(t / block_s).astype(int)
    nb = block.max() + 1
    if nb >= 5:
        for _ in range(bootstrap):
            z = float(np.median(rng.choice(b, len(b), replace=True))) if len(b) > 1 else base
            try:
                draws.append(fit(f + r * rng.choice([-1.0, 1.0], nb)[block], z)[1])
            except ValueError:
                pass
    ci = np.quantile(draws, [0.025, 0.975]).tolist() if len(draws) >= max(20, 0.75 * bootstrap) else None
    return dict(
        tau_s=tau,
        amplitude=a,
        baseline=base,
        half_life_s=tau * np.log(2),
        tau_ci95_s=ci,
        relative_width=(ci[1] - ci[0]) / tau if ci else None,
        r2=r2,
        t=t.tolist(),
        observed=y.tolist(),
        fitted=f.tolist(),
        n=len(t),
        bootstrap_success=len(draws),
        bootstrap_requested=bootstrap,
        uncertainty="wild time-block residual bootstrap; baseline IID resampled; approximate conditional interval",
    )


def delay_precision(t, x, y, *, step=1.0, max_lag_s=6.0, bootstrap=99, block_s=12.0, seed=42):
    """Bootstrap shared time blocks of lag-specific pair contributions; never bridge gaps."""
    t, x, y = map(lambda v: np.asarray(v, float), (t, x, y))
    if (
        t.ndim != 1
        or t.shape != x.shape
        or t.shape != y.shape
        or len(t) < 40
        or step <= 0
        or block_s <= 0
        or max_lag_s < step
        or not np.isfinite(t).all()
        or np.any(np.diff(t) <= 0)
    ):
        raise ValueError("Invalid paired observations")
    ix = np.rint((t - t[0]) / step).astype(int)
    if len(np.unique(ix)) != len(ix) or np.max(np.abs(t - t[0] - ix * step)) > 0.4 * step or ix[-1] > 200000:
        raise ValueError("Unsupported sampling grid")
    n = ix[-1] + 1
    a = np.full(n, np.nan)
    b = a.copy()
    a[ix] = x
    b[ix] = y
    k = int(max_lag_s / step)
    lags = np.arange(-k, k + 1)
    blocks = np.floor(np.arange(n) * step / block_s).astype(int)
    nb = blocks[-1] + 1
    if nb < 5:
        raise ValueError("Too few temporal blocks")
    stats = np.zeros((len(lags), nb, 6))
    for j, l in enumerate(lags):
        i = np.arange(max(0, -l), min(n, n - l))
        u, v = a[i], b[i + l]
        good = np.isfinite(u) & np.isfinite(v)
        i, u, v = i[good], u[good], v[good]
        for z, w in enumerate((np.ones(len(i)), u, v, u * u, v * v, u * v)):
            stats[j, :, z] = np.bincount(blocks[i], weights=w, minlength=nb)

    def corr(s):
        c, sx, sy, xx, yy, xy = np.moveaxis(s, -1, 0)
        den = np.sqrt(np.maximum(xx - sx * sx / np.maximum(c, 1), 0) * np.maximum(yy - sy * sy / np.maximum(c, 1), 0))
        return np.divide(xy - sx * sy / np.maximum(c, 1), den, out=np.full_like(den, np.nan), where=(den > 1e-12) & (c >= 40))

    r = corr(stats.sum(1))
    if not np.isfinite(r).any():
        raise ValueError("Insufficient paired support")
    best = int(np.nanargmax(abs(r)))
    if abs(r[best]) < 0.35 or best in (0, len(lags) - 1):
        raise ValueError("Weak or boundary lag estimate")
    rng = np.random.default_rng(seed)
    weights = rng.multinomial(nb, np.full(nb, 1 / nb), size=bootstrap)
    rs = corr(np.einsum("ib,jbk->ijk", weights, stats))
    ok = np.isfinite(rs).any(1)
    draws = lags[np.argmax(np.where(np.isfinite(rs[ok]), abs(rs[ok]), -np.inf), axis=1)] * step
    ci = None
    if len(draws) >= max(20, 0.8 * bootstrap):
        lo, hi = np.quantile(draws, [0.025, 0.975])
        ci = [float(lo - step / 2), float(hi + step / 2)]
    return dict(
        lag_s=float(lags[best] * step),
        r=float(r[best]),
        lag_ci95_s=ci,
        width_s=ci[1] - ci[0] if ci else None,
        pairs=int(stats[best, :, 0].sum()),
        bootstrap_success=len(draws),
        status="approximate shared time-block percentile interval; empirical coverage required",
        lag_curve=[[float(l * step), float(v) if np.isfinite(v) else None] for l, v in zip(lags, r)],
    )


def estimate_clock_mapping(device_s, host_receive_s):
    """Approximate affine mapping from one-way receive observations; offset contains latency."""
    x, y = np.asarray(device_s, float), np.asarray(host_receive_s, float)
    if (
        x.ndim != 1
        or x.shape != y.shape
        or len(x) < 20
        or not np.isfinite([x, y]).all()
        or np.any(np.diff(x) <= 0)
        or x[-1] - x[0] < 30
    ):
        raise ValueError("Insufficient clock observations")
    dx = x - x[0]
    dy = y - y[0]
    slope, offset = np.polyfit(dx, dy, 1)
    res = dy - (slope * dx + offset)
    gate = res <= np.quantile(res, 0.35)
    if gate.sum() < 8 or np.ptp(dx[gate]) < 20:
        raise ValueError("Insufficient low-latency span")
    slope, offset = np.polyfit(dx[gate], dy[gate], 1)
    r = dy - (slope * dx + offset)
    if abs(slope - 1) > 0.01:
        raise ValueError("Clock mapping not stable")
    return dict(
        slope=float(slope),
        drift_ppm=float((slope - 1) * 1e6),
        offset_s=float(y[0] + offset - slope * x[0]),
        residual_p95_s=float(np.quantile(abs(r), 0.95)),
        status="approximate one-way host receive mapping; latency and sensor FIFO age unresolved",
    )


def wavelet_relationship(x, y, fs, frequencies):
    """Time-smoothed Morlet wavelet coherence and phase-locking value (PLV) per scale."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import fftconvolve

    x, y = np.asarray(x, float), np.asarray(y, float)
    f = np.asarray(frequencies, float)
    if (
        x.ndim != 1
        or x.shape != y.shape
        or len(x) < 128
        or not np.isfinite([x, y]).all()
        or fs <= 0
        or not len(f)
        or np.any(f <= 0)
        or np.any(f >= fs / 2)
        or np.any(f * len(x) / fs < 8)
    ):
        raise ValueError("Insufficient regular stationary support")
    x = x - x.mean()
    y = y - y.mean()
    coh = []
    plv = []
    valid = []
    for hz in f:
        scale = 6 / (2 * np.pi * hz)
        m = int(np.ceil(4 * scale * fs))
        t = np.arange(-m, m + 1) / fs
        w = np.exp(2j * np.pi * hz * t) * np.exp(-t * t / (2 * scale * scale))
        w -= w.mean()
        w /= np.sqrt(np.sum(abs(w) ** 2))
        a = fftconvolve(x, w, mode="same")
        b = fftconvolve(y, w, mode="same")
        sigma = max(1, scale * fs)
        sm = lambda z: gaussian_filter1d(z, sigma)
        cross = sm(a * np.conj(b))
        den = sm(abs(a) ** 2) * sm(abs(b) ** 2)
        c = np.clip(abs(cross) ** 2 / np.maximum(den, 1e-18), 0, 1)
        edge = int(np.ceil(3 * scale * fs))
        ok = np.arange(len(x))
        ok = (ok >= edge) & (ok < len(x) - edge) & (den > 1e-12)
        phase = (a * np.conj(b))[ok]
        phase = phase[abs(phase) > 1e-12]
        coh.append([float(v) if good else None for v, good in zip(c, ok)])
        plv.append(float(abs(np.mean(phase / abs(phase)))) if len(phase) else None)
        valid.append(int(ok.sum()))
    return dict(
        frequency_hz=f.tolist(),
        coherence=coh,
        phase_locking=plv,
        valid_samples=valid,
        status="time-smoothed Morlet coherence per scale; edge excluded; exploratory no significance calibration",
    )


def motion_events(rows, threshold=0.12, quiet_s=5):
    """Detect motion bouts from explicit 3-axis acceleration (in g) rows."""
    a = [(r["timestamp_s"], r["accel_g"]) for r in rows if "accel_g" in r]
    if len(a) < 5:
        return []
    t = np.array([r[0] for r in a])
    v = np.asarray([r[1] for r in a])
    active = np.abs(np.linalg.norm(v, axis=1) - 1) > threshold
    out = []
    start = last = None
    for i, m in enumerate(active):
        if i and t[i] - t[i - 1] > 3:
            start = last = None
        if m:
            if start is None:
                start = i
            last = i
        elif last is not None and t[i] - t[last] >= quiet_s:
            if t[last] - t[start] >= 3:
                out.append(
                    dict(
                        start=float(t[start]),
                        end=float(t[last]),
                        confirmed_quiet_at=float(t[i]),
                        intensity=float(np.mean(np.abs(np.linalg.norm(v[start : last + 1], axis=1) - 1))),
                    )
                )
            start = last = None
    return out
