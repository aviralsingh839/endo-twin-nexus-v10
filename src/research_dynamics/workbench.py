"""Research-only operations over persisted observations (V11 Final Engineering). Never consumes clinical labels."""
from __future__ import annotations

import numpy as np
from .signal_dynamics import align_series, network, recovery_precision, wavelet_relationship
from .modeling_validation import (
    forecast_local_level,
    multivariate_forecast,
    online_change_probability,
    rank_observations,
    signature,
    walk_forward,
)

METRICS = {"hr_bpm", "rmssd_ms", "skin_temp_c", "gsr_tonic"}


def analyze(rows, payload):
    kind = payload["kind"]
    metric = payload.get("metric", "hr_bpm")
    if metric not in METRICS:
        raise ValueError("Unsupported channel")
    if not rows or any(r.get("provenance") != "LIVE_HARDWARE" for r in rows):
        raise ValueError("No eligible live observations")

    def series(k):
        v = [(r["timestamp_s"], r[k]) for r in rows if k in r]
        return np.array(v, float).T if v else (np.array([]), np.array([]))

    t, y = series(metric)
    if kind == "echo":
        if metric == "rmssd_ms":
            raise ValueError("Live RMSSD windows overlap; independent HRV windows required")
        a, b, c, d = [float(payload[k]) for k in ("baseline_start", "baseline_end", "event_end", "recovery_end")]
        if not a < b <= c < d:
            raise ValueError("Invalid event boundaries")
        base = y[(t >= a) & (t < b)]
        mask = (t >= c) & (t <= d)
        if len(base) < 10:
            raise ValueError("Insufficient baseline")
        return recovery_precision(t[mask], y[mask], base, event_end=c, step=max(1.0, float(np.median(np.diff(t)))), bootstrap=50)

    if kind == "sync":
        data = {k: series(k) for k in sorted(METRICS - {"rmssd_ms"}) if sum(k in r for r in rows) >= 80}
        return network(data, step=float(payload.get("step", 2)), max_lag_s=10, surrogates=39)

    if kind in ("wavelet", "multivariate"):
        data = {k: series(k) for k in sorted(METRICS - {"rmssd_ms"}) if sum(k in r for r in rows) >= 100}
        step = float(payload.get("step", 2))
        grid, aligned = align_series(data, step)
        names = list(aligned)
        matrix = np.column_stack(list(aligned.values()))
        ok = np.isfinite(matrix).all(1)
        ix = np.flatnonzero(ok)
        runs = np.split(ix, np.flatnonzero(np.diff(ix) != 1) + 1)
        run = max(runs, key=len)
        if kind == "wavelet":
            if len(run) < 128:
                raise ValueError("Need 128 contiguous aligned observations")
            pair = payload.get("pair", names[:2])
            a, b = pair
            if a == b or a not in names or b not in names:
                raise ValueError("Invalid signal pair")
            f = np.geomspace(max(8 / (len(run) * step), 0.01 / step), 0.4 / step, 8)
            return {"pair": pair, "time_s": grid[run].tolist(), **wavelet_relationship(aligned[a][run], aligned[b][run], 1 / step, f)}
        if len(run) < 61:
            raise ValueError("Need 61 contiguous aligned observations")
        run = run[-300:]
        return {"channels": names, "step_s": step, **multivariate_forecast(matrix[run])}

    if kind == "forecast":
        if len(t) < 30 or np.max(np.diff(t)) > 3 * np.median(np.diff(t)):
            raise ValueError("Need continuous regularly sampled observations")
        return {
            "forecast": forecast_local_level(y),
            "evaluation": walk_forward(y[-300:]),
            "change_probability": online_change_probability(y[-300:], prior_mean=float(y[0])),
            "status": "sample-index forecast; not a medical prediction",
        }

    if kind == "des":
        split = float(payload["reference_end"])
        ref = {}
        current = {}
        for k in METRICS - {"rmssd_ms"}:
            kt, ky = series(k)
            before = ky[kt < split]
            after = ky[kt >= split]
            bins = np.floor((kt[kt < split] - kt[0]) / 180) if len(kt) else []
            ref[k] = [float(np.median(before[bins == z])) for z in np.unique(bins)] if len(before) else []
            current[k] = float(np.median(after)) if len(after) else None
        return signature(current, ref)

    if kind == "query":
        return {
            "candidates": rank_observations(payload["covariance"], payload["candidates"], float(payload.get("cost_weight", 1))),
            "status": "researcher-supplied observation model, not learned from telemetry",
        }

    raise ValueError("Unsupported analysis")
