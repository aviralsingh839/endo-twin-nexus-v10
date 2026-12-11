"""Consolidated V11 Modeling, Forecasting, DES, Query, Acquisition & Validation.

Combines forecast, des, query, acquisition, and validation into a single cohesive module.
Experimental research primitives only; not diagnostic or clinical advice.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
from scipy.special import logsumexp
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


# ---------------------------------------------------------------------------
# ENDO-FORECAST: Resilience, Kalman Local-Level & BOCPD (formerly forecast.py)
# ---------------------------------------------------------------------------

def rolling_resilience(values, window=30):
    """Chronological exploratory resilience features (variance & lag-1 autocorrelation)."""
    x = np.asarray(values, float)
    if x.ndim != 1 or window < 10:
        raise ValueError("Need one signal and window >=10")
    rows = []
    for end in range(window, len(x) + 1):
        w = x[end - window : end]
        if not np.isfinite(w).all() or min(np.std(w[:-1]), np.std(w[1:])) < 1e-12:
            continue
        t = np.arange(window)
        d = w - np.polyval(np.polyfit(t, w, 1), t)
        if min(np.std(d[:-1]), np.std(d[1:])) < 1e-12:
            continue
        rows.append(
            {
                "end_index": end - 1,
                "variance": float(np.var(d, ddof=1)),
                "lag1": float(np.corrcoef(d[:-1], d[1:])[0, 1]),
            }
        )
    return rows


def forecast_local_level(values, horizon=5, process_variance=1.0, measurement_variance=1.0):
    """Local-level Kalman forecast, variances supplied by researcher. No biological event probabilities."""
    x = np.asarray(values, float)
    if (
        x.ndim != 1
        or len(x) < 10
        or not 1 <= horizon <= 100
        or not np.isfinite([process_variance, measurement_variance]).all()
        or min(process_variance, measurement_variance) <= 0
    ):
        raise ValueError("Invalid forecast configuration")
    finite = np.flatnonzero(np.isfinite(x))
    if len(finite) < 10:
        raise ValueError("Insufficient observations")
    m = float(x[finite[0]])
    v = measurement_variance
    for y in x[finite[0] + 1 :]:
        v += process_variance
        if np.isfinite(y):
            k = v / (v + measurement_variance)
            m += k * (y - m)
            v *= 1 - k
    sd = np.sqrt(v + process_variance * np.arange(1, horizon + 1) + measurement_variance)
    return {
        "mean": [m] * horizon,
        "lower95": (m - 1.96 * sd).tolist(),
        "upper95": (m + 1.96 * sd).tolist(),
        "status": "model-conditional forecast; empirical interval coverage unverified",
    }


def walk_forward(values, initial=20, process_variance=1.0, measurement_variance=1.0):
    """Walk-forward one-step evaluation comparing local-level Kalman vs persistence."""
    x = np.asarray(values, float)
    errors = []
    persistence = []
    covered = []
    if initial < 10 or len(x) <= initial or not np.isfinite(x).all():
        raise ValueError("Need finite chronological data")
    for i in range(initial, len(x)):
        r = forecast_local_level(x[:i], 1, process_variance, measurement_variance)
        errors.append(abs(x[i] - r["mean"][0]))
        persistence.append(abs(x[i] - x[i - 1]))
        covered.append(r["lower95"][0] <= x[i] <= r["upper95"][0])
    return {
        "mae": float(np.mean(errors)),
        "persistence_mae": float(np.mean(persistence)),
        "coverage95": float(np.mean(covered)),
        "n": len(errors),
    }


def online_change_probability(values, hazard=0.02, noise_variance=1.0, prior_mean=0.0, prior_variance=100.0, max_run=500):
    """BOCPD with known Gaussian noise and conjugate normal mean, bounded run-length truncation."""
    x = np.asarray(values, float)
    if (
        x.ndim != 1
        or not np.isfinite(x).all()
        or not 0 < hazard < 1
        or min(noise_variance, prior_variance) <= 0
        or max_run < 2
    ):
        raise ValueError("Invalid change-point model")
    r = np.array([1.0])
    m = np.array([prior_mean])
    v = np.array([prior_variance])
    out = []
    for y in x:
        def logpdf(mu, var):
            return -0.5 * (np.log(2 * np.pi * var) + (y - mu) ** 2 / var)

        lp = np.log(np.maximum(r, 1e-300))
        grow = lp + np.log1p(-hazard) + logpdf(m, v + noise_variance)
        change = np.log(hazard) + logpdf(prior_mean, prior_variance + noise_variance) + logsumexp(lp)
        log = np.r_[change, grow][: max_run + 1]
        r = np.exp(log - logsumexp(log))
        out.append(float(r[0]))
        mu = np.r_[prior_mean, m][: len(r)]
        var = np.r_[prior_variance, v][: len(r)]
        v = 1 / (1 / var + 1 / noise_variance)
        m = v * (mu / var + y / noise_variance)
    return out


# ---------------------------------------------------------------------------
# DES: Dynamic Endocrine Signature Vector & Redundancy (formerly des.py)
# ---------------------------------------------------------------------------

def signature(current, reference, uncertainties=None, minimum=8):
    """DES vector of contextual standardized deviations, not a clinical score."""
    uncertainties = uncertainties or {}
    result = {}
    for name, val in current.items():
        x = np.array(reference.get(name, []), float)
        x = x[np.isfinite(x)]
        if val is None or not np.isfinite(val) or len(x) < minimum:
            result[name] = {"status": "insufficient_reference_or_measurement"}
            continue
        mean = float(np.mean(x))
        sd = float(np.std(x, ddof=1))
        if sd <= 1e-9:
            result[name] = {"status": "reference_variability_unidentifiable"}
            continue
        se = uncertainties.get(name)
        z = (float(val) - mean) / sd
        result[name] = {
            "value": float(val),
            "reference_mean": mean,
            "reference_sd": sd,
            "reference_n": len(x),
            "z": z,
            "z_se_conditional": (
                float(np.sqrt(se**2 + sd**2 / len(x)) / sd)
                if se is not None and np.isfinite(se) and se >= 0
                else None
            ),
            "status": "experimental",
        }
    return {
        "features": result,
        "status": "experimental DES vector; no endocrine inference",
        "reference_requirements": "independent historical context-matched observations; caller must verify",
    }


def redundancy(matrix):
    """Collinearity / rank / condition-number diagnostic for a reference feature matrix."""
    x = np.asarray(matrix, float)
    if x.ndim != 2 or x.shape[0] < 3 or not np.isfinite(x).all() or np.any(np.std(x, axis=0) <= 1e-9):
        raise ValueError("Need complete nonconstant independent reference rows")
    z = (x - x.mean(0)) / x.std(0)
    s = np.linalg.svd(z, compute_uv=False)
    rank = int(np.linalg.matrix_rank(z))
    return {
        "correlation": np.atleast_2d(np.corrcoef(z, rowvar=False)).tolist(),
        "rank": rank,
        "features": x.shape[1],
        "condition_number": float(s[0] / s[-1]) if rank == x.shape[1] else None,
    }


# ---------------------------------------------------------------------------
# ENDO-QUERY: Gaussian Linear Value of Information (formerly query.py)
# ---------------------------------------------------------------------------

def rank_observations(cov, candidates, cost_weight=1.0):
    """Gaussian linear value of information, conditional on researcher-supplied model."""
    cov = np.asarray(cov, float)
    if (
        cov.ndim != 2
        or cov.shape[0] != cov.shape[1]
        or not np.isfinite(cov).all()
        or not np.allclose(cov, cov.T)
        or np.min(np.linalg.eigvalsh(cov)) < -1e-10
        or cost_weight < 0
    ):
        raise ValueError("Invalid covariance or cost weight")
    rows = []
    for c in candidates:
        h = np.asarray(c["sensitivity"], float)
        noise = float(c["noise_variance"])
        cost = float(c["cost"])
        if h.shape != (len(cov),) or not np.isfinite(h).all() or not np.isfinite([noise, cost]).all() or noise <= 0 or cost < 0:
            raise ValueError("Invalid measurement model")
        gain = 0.5 * np.log1p(max(0, float(h @ cov @ h)) / noise)
        rows.append(
            {
                "name": str(c["name"]),
                "information_gain_nats": float(gain),
                "utility": float(gain - cost_weight * cost),
                "status": "model-conditional research estimate; not a medical recommendation",
            }
        )
    return sorted(rows, key=lambda r: r["utility"], reverse=True)


# ---------------------------------------------------------------------------
# Adaptive Acquisition Controller (formerly acquisition.py)
# ---------------------------------------------------------------------------

@dataclass
class Controller:
    """Reference controller for host-guided acquisition, evaluated only in software-in-the-loop."""
    min_recovery_s: float = 40
    max_recovery_s: float = 180
    relative_tau_width: float = 0.4
    lag_width_s: float = 2.0
    state: str = "PASSIVE"
    recovery_start: float = 0
    last_t: float = -1

    def step(self, t, moving, quality, tau_width=None, lag_width=None, battery=None):
        if not math.isfinite(t) or t < self.last_t or not 0 <= quality <= 1:
            raise ValueError("Invalid controller input")
        self.last_t = t
        if battery is not None and not 0 <= battery <= 1:
            raise ValueError("Invalid battery fraction")
        if battery is not None and battery < 0.1:
            self.state = "PASSIVE"
            return self.state, "battery_limit"
        if moving:
            self.state = "EVENT"
            return self.state, "motion_detected"
        if self.state == "PASSIVE":
            return self.state, "monitor"
        if self.state == "EVENT":
            self.recovery_start = t
            self.state = "RECOVERY"
        elapsed = t - self.recovery_start
        if elapsed >= self.max_recovery_s:
            self.state = "PASSIVE"
            return self.state, "duration_limit"
        if quality < 0.5:
            self.state = "QUALITY"
            return self.state, "low_quality"
        if elapsed >= self.min_recovery_s:
            if (
                tau_width is not None
                and lag_width is not None
                and math.isfinite(tau_width)
                and math.isfinite(lag_width)
                and 0 <= tau_width <= self.relative_tau_width
                and 0 <= lag_width <= self.lag_width_s
            ):
                self.state = "PASSIVE"
                return self.state, "uncertainty_target_met"
            self.state = "EXTEND"
            return self.state, "insufficient_precision"
        self.state = "RECOVERY"
        return self.state, "minimum_window"


# ---------------------------------------------------------------------------
# Participant-Grouped Nested CV, LAC Conformal & A-H Ablation (formerly validation.py)
# ---------------------------------------------------------------------------

def nested_grouped(X, y, groups, outer=5, inner=3, seed=42, bootstrap=300, return_predictions=False):
    """Participant-grouped nested cross-validation with fold-isolated preprocessing."""
    X, y, g = np.asarray(X, float), np.asarray(y), np.asarray(groups)
    if X.ndim != 2 or not len(X) == len(y) == len(g) or set(np.unique(y)) != {0, 1}:
        raise ValueError("Invalid binary cohort")
    if any(str(z).strip().lower() in ("", "none", "nan") for z in g):
        raise ValueError("Participant IDs required")
    if any(len(np.unique(y[g == z])) != 1 for z in np.unique(g)):
        raise ValueError("This evaluator requires one outcome per participant")
    oof = np.full(len(y), np.nan)
    folds = []
    for k, (tr, te) in enumerate(StratifiedGroupKFold(outer, shuffle=True, random_state=seed).split(X, y, g)):
        assert not set(g[tr]) & set(g[te])
        if len(np.unique(y[tr])) != 2 or len(np.unique(y[te])) != 2:
            raise ValueError("Insufficient class representation by participant")
        cv = list(StratifiedGroupKFold(inner, shuffle=True, random_state=seed + k + 1).split(X[tr], y[tr], g[tr]))
        if any(len(np.unique(y[tr][a])) != 2 or len(np.unique(y[tr][b])) != 2 for a, b in cv):
            raise ValueError("Insufficient inner class representation")
        pipeline = Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                ("scale", StandardScaler()),
                ("model", LogisticRegression(max_iter=1000)),
            ]
        )
        search = GridSearchCV(pipeline, {"model__C": [0.01, 0.1, 1, 10]}, cv=cv, scoring="roc_auc", error_score="raise")
        search.fit(X[tr], y[tr])
        oof[te] = search.predict_proba(X[te])[:, 1]
        folds.append(
            {
                "train_participants": sorted(map(str, set(g[tr]))),
                "test_participants": sorted(map(str, set(g[te]))),
                "parameters": search.best_params_,
            }
        )
    ids = np.unique(g)
    labels = np.array([y[g == z][0] for z in ids])
    probs = np.array([oof[g == z].mean() for z in ids])
    rng = np.random.default_rng(seed)

    def metrics(a, b):
        return {
            "roc_auc": float(roc_auc_score(a, b)),
            "pr_auc": float(average_precision_score(a, b)),
            "brier": float(brier_score_loss(a, b)),
        }

    point = metrics(labels, probs)
    bs = []
    for _ in range(bootstrap):
        i = rng.integers(len(ids), size=len(ids))
        if len(np.unique(labels[i])) == 2:
            bs.append(metrics(labels[i], probs[i]))
    result = {
        "metrics": point,
        "participant_bootstrap_ci": {
            k: np.percentile([b[k] for b in bs], [2.5, 97.5]).tolist() if bs else None for k in point
        },
        "folds": folds,
        "participants": len(ids),
        "seed": seed,
        "status": "research cross-validation only; not external validation",
    }
    if return_predictions:
        result["_participant_predictions"] = (labels, probs)
    return result


def conformal_threshold(cal_prob, cal_y, alpha=0.1):
    """Independent split-conformal LAC non-conformity quantile."""
    p, y = np.asarray(cal_prob, float), np.asarray(cal_y, int)
    if (
        p.ndim != 1
        or p.shape != y.shape
        or len(p) < 10
        or not 0 < alpha < 1
        or not np.isfinite(p).all()
        or np.any((p < 0) | (p > 1))
        or not set(y) <= {0, 1}
    ):
        raise ValueError("Invalid independent calibration observations")
    scores = 1 - np.where(y == 1, p, 1 - p)
    rank = int(np.ceil((len(p) + 1) * (1 - alpha)))
    return 1.0 if rank > len(p) else float(np.sort(scores)[rank - 1])


def conformal_set(p, q):
    """Compute LAC conformal prediction set and abstention flag."""
    if not 0 <= p <= 1 or not 0 <= q <= 1:
        raise ValueError("Invalid probability/threshold")
    labels = [i for i, score in enumerate((p, 1 - p)) if score <= q]
    return {"prediction_set": labels, "abstain": len(labels) != 1}


def paired_comparisons(pred, seed=42, bootstrap=300):
    """Conditional paired participant bootstrap with Bonferroni simultaneous intervals for 8 contrasts."""
    rng = np.random.default_rng(seed)
    out = {}
    for a, b in [("D", "E"), ("D", "F"), ("D", "G"), ("G", "H")]:
        y, p = pred[a]
        yy, q = pred[b]
        if not np.array_equal(y, yy):
            raise ValueError("Participant order mismatch")

        def effect(ix):
            return [roc_auc_score(y[ix], q[ix]) - roc_auc_score(y[ix], p[ix]), brier_score_loss(y[ix], p[ix]) - brier_score_loss(y[ix], q[ix])]

        ix = np.arange(len(y))
        point = effect(ix)
        draw = []
        for _ in range(bootstrap):
            j = rng.choice(ix, len(ix), replace=True)
            if len(np.unique(y[j])) == 2:
                draw.append(effect(j))
        bounds = np.quantile(draw, [0.05 / 16, 1 - 0.05 / 16], axis=0).T.tolist() if draw else [None, None]
        out[b + " minus " + a] = {
            "auc_difference": float(point[0]),
            "brier_improvement": float(point[1]),
            "familywise_ci": bounds,
            "participants": len(y),
            "bootstrap_success": len(draw),
        }
    return out


def comparative_ablation(X, y, groups, feature_groups, outer=5, inner=3, seed=42, bootstrap=300):
    """A-H comparisons with fixed cohort/splits and Bonferroni paired participant contrasts."""
    X = np.asarray(X, float)
    keys = ["symptoms", "wearable", "baseline", "recovery", "sync", "context"]
    if X.ndim != 2 or set(feature_groups) != set(keys):
        raise ValueError("Require six prespecified feature groups")
    all_cols = [i for k in keys for i in feature_groups[k]]
    if (
        any(not isinstance(i, (int, np.integer)) or not 0 <= i < X.shape[1] for i in all_cols)
        or len(set(all_cols)) != len(all_cols)
        or any(not feature_groups[k] for k in keys)
    ):
        raise ValueError("Feature groups must be nonempty and disjoint")
    config = {
        "A": ["symptoms"],
        "B": ["wearable"],
        "C": keys[:2],
        "D": keys[:3],
        "E": keys[:4],
        "F": keys[:3] + ["sync"],
        "G": keys[:5],
        "H": keys,
    }
    out = {}
    for name, ks in config.items():
        cols = [i for k in ks for i in feature_groups[k]]
        out[name] = nested_grouped(X[:, cols], y, groups, outer, inner, seed, bootstrap, return_predictions=True)
    pred = {k: v.pop("_participant_predictions") for k, v in out.items()}
    paired = paired_comparisons(pred, seed, bootstrap)
    return {
        "paired_comparisons": paired,
        "models": out,
        "configuration": config,
        "feature_groups": feature_groups,
        "seed": seed,
        "status": "A-H exploratory grouped CV; H includes context, but not separate conformal calibration; no clinical performance claim",
        "limitations": "conditional paired bootstrap of out-of-fold predictions, not retraining uncertainty; independent calibration requires separate cohort",
    }


def independent_calibration(train_X, train_y, train_g, cal_X, cal_y, cal_g, test_X, test_y, test_g, alpha=0.1):
    """Disjoint participant-level training, split-conformal calibration, and test evaluation."""
    def aggregate(X, y, g):
        X, y, g = np.asarray(X, float), np.asarray(y), np.asarray(g)
        ids = np.unique(g)
        if not len(ids) or any(len(np.unique(y[g == i])) != 1 for i in ids):
            raise ValueError("Inconsistent participant labels")
        return np.array([np.nanmedian(X[g == i], axis=0) for i in ids]), np.array([y[g == i][0] for i in ids]), set(ids)

    a, y, g = aggregate(train_X, train_y, train_g)
    b, z, h = aggregate(cal_X, cal_y, cal_g)
    c, w, j = aggregate(test_X, test_y, test_g)
    if g & h or g & j or h & j:
        raise ValueError("Overlapping participants")
    pipe = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler()), ("model", LogisticRegression(max_iter=1000))])
    pipe.fit(a, y)
    q = conformal_threshold(pipe.predict_proba(b)[:, 1], z, alpha)
    sets = [conformal_set(float(v), q) for v in pipe.predict_proba(c)[:, 1]]
    return dict(
        threshold=q,
        coverage=float(np.mean([label in s["prediction_set"] for label, s in zip(w, sets)])),
        abstention=float(np.mean([s["abstain"] for s in sets])),
        test_participants=len(j),
        calibration_participants=len(h),
        status="independent participant split; assumes exchangeable participants",
    )


# ---------------------------------------------------------------------------
# V11 Final Engineering: Multivariate Ridge VAR, Alert Eval & Longitudinal DES
# ---------------------------------------------------------------------------

def multivariate_forecast(values, horizon=5, initial=40, alpha=1.0):
    """One-step ridge VAR; past-only standardization and residual quantiles from walk-forward calibration."""
    from sklearn.linear_model import Ridge

    x = np.asarray(values, float)
    if x.ndim != 2 or x.shape[1] < 2 or len(x) <= initial + 20 or not np.isfinite(x).all() or horizon < 1 or horizon > 30 or initial < 20:
        raise ValueError("Need regular complete multichannel series")

    def train(z):
        mean = z.mean(0)
        sd = z.std(0)
        sd[sd < 1e-8] = 1
        v = (z - mean) / sd
        return Ridge(alpha=alpha).fit(v[:-1], v[1:]), mean, sd

    errs = []
    pers = []
    actual = []
    forecast = []
    for i in range(initial, len(x)):
        m, mean, sd = train(x[:i])
        p = m.predict(((x[i - 1] - mean) / sd)[None])[0] * sd + mean
        errs.append(x[i] - p)
        pers.append(x[i] - x[i - 1])
        actual.append(x[i].tolist())
        forecast.append(p.tolist())
    model, mean, sd = train(x)
    p = x[-1]
    f = []
    for _ in range(horizon):
        p = model.predict(((p - mean) / sd)[None])[0] * sd + mean
        f.append(p.tolist())
    e = np.asarray(errs)
    q = np.quantile(e, [0.025, 0.975], axis=0)
    return dict(
        mean=f,
        one_step_lower=(np.asarray(f[0]) + q[0]).tolist(),
        one_step_upper=(np.asarray(f[0]) + q[1]).tolist(),
        mae=np.mean(abs(e), 0).tolist(),
        persistence_mae=np.mean(abs(np.asarray(pers)), 0).tolist(),
        actual=actual,
        predicted=forecast,
        status="past-only one-step residual quantiles; multi-step intervals not calibrated",
    )


def alert_evaluation(t, alert, events, lead_window_s):
    """Evaluate alert lead times and false-alert episodes against independently dated events."""
    t = np.asarray(t, float)
    a = np.asarray(alert, bool)
    e = np.asarray(events, float)
    if (
        t.ndim != 1
        or a.shape != t.shape
        or not len(t)
        or not np.isfinite(t).all()
        or np.any(np.diff(t) <= 0)
        or not np.isfinite(e).all()
        or lead_window_s <= 0
    ):
        raise ValueError("Invalid event evaluation")
    starts = t[a & ~np.r_[False, a[:-1]]]
    used = set()
    leads = []
    for event in sorted(e):
        eligible = [(i, event - z) for i, z in enumerate(starts) if i not in used and 0 < event - z <= lead_window_s]
        if eligible:
            i, l = min(eligible, key=lambda p: p[1])
            used.add(i)
            leads.append(float(l))
    return dict(
        events=len(e),
        detected=len(leads),
        alert_episodes=len(starts),
        false_alerts=len(starts) - len(used),
        lead_times_s=leads,
        status="requires independently established outcomes and prospectively defined alert thresholds",
    )


DES_CHANNELS = ("hr_bpm", "skin_temp_c", "gsr_tonic")


def session_features(rows, labs=(), event_boundaries=None):
    """Extract session-level DES features, recovery tau, lag coupling, and reviewed labs."""
    from datetime import datetime
    from .signal_dynamics import delay_precision, motion_events, recovery_precision

    if len(rows) < 20 or any(r.get("provenance") != "LIVE_HARDWARE" for r in rows):
        raise ValueError("Need live session observations")
    t = np.array([r["timestamp_s"] for r in rows], float)
    if not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError("Invalid session clock")
    features = {}
    unc = {}
    diagnostics = {}
    series = {}
    events = motion_events(rows)
    event = event_boundaries or (events[-1] if events else None)
    if event and not t[0] <= float(event["start"]) < float(event["end"]) <= t[-1]:
        raise ValueError("Event outside recorded session")
    for k in DES_CHANNELS:
        vals = np.array([r.get(k, np.nan) for r in rows], float)
        good = np.isfinite(vals)
        series[k] = vals
        if good.sum() < 20:
            continue
        x = vals[good]
        features[k + ".median"] = float(np.median(x))
        bins = np.floor((t[good] - t[0]) / 30)
        med = [np.median(x[bins == i]) for i in np.unique(bins)]
        if len(med) >= 4:
            unc[k + ".median"] = float(np.std(med, ddof=1) / np.sqrt(len(med)))
        if event:
            a, b = float(event["start"]), float(event["end"])
            pre = good & (t >= a - 60) & (t < a)
            post = good & (t >= b) & (t <= b + 180)
            if pre.sum() >= 10:
                try:
                    f = recovery_precision(t[post], vals[post], vals[pre], event_end=b, step=max(1.0, float(np.median(np.diff(t)))), bootstrap=39)
                    features[k + ".tau"] = f["tau_s"]
                    diagnostics[k + ".recovery"] = f
                    if f["tau_ci95_s"]:
                        unc[k + ".tau"] = (f["tau_ci95_s"][1] - f["tau_ci95_s"][0]) / 3.92
                except ValueError as e:
                    diagnostics[k + ".recovery_rejected"] = str(e)
        if good.all() and len(t) >= 30 and np.max(np.diff(t)) <= 1.5 * np.median(np.diff(t)):
            r = rolling_resilience(vals[-min(len(vals), 300) :])
            if r:
                features[k + ".lag1"] = r[-1]["lag1"]
                features[k + ".variance"] = r[-1]["variance"]
    for i, k in enumerate(DES_CHANNELS):
        for l in DES_CHANNELS[i + 1 :]:
            good = np.isfinite(series[k]) & np.isfinite(series[l])
            name = k + "~" + l
            if good.sum() < 50:
                continue
            try:
                dt = float(np.median(np.diff(t)))
                f = delay_precision(t[good], series[k][good], series[l][good], step=dt, block_s=max(12, 12 * dt), max_lag_s=max(6, 2 * dt))
                features[name + ".lag"] = f["lag_s"]
                features[name + ".r"] = f["r"]
                diagnostics[name] = f
                if f["lag_ci95_s"]:
                    unc[name + ".lag"] = f["width_s"] / 3.92
            except ValueError as e:
                diagnostics[name + ".rejected"] = str(e)
    if events:
        features["activity.mean_intensity_g"] = float(np.mean([r["intensity"] for r in events]))
        features["activity.bouts"] = float(len(events))
    lab_ids = []
    for r in sorted(labs, key=lambda r: r["timestamp"]):
        ts = datetime.fromisoformat(r["timestamp"]).timestamp()
        if r.get("review_status") == "accepted" and t[0] <= ts <= t[-1]:
            k = "lab." + r["analyte"] + "." + r["unit"]
            features[k] = r["value"]
            lab_ids.append(r.get("id"))
            if r.get("uncertainty") is not None:
                unc[k] = r["uncertainty"]
            else:
                unc.pop(k, None)
    return dict(
        features=features,
        uncertainties=unc,
        events=events,
        diagnostics=diagnostics,
        lab_record_ids=lab_ids,
        start_s=float(t[0]),
        end_s=float(t[-1]),
        status="experimental, host-clock session summaries; not diagnosis",
    )


def historical_signature(current, history, context, minimum=8):
    """Compare current session against strictly earlier context- and time-matched historical sessions."""
    start = current["start_s"]
    hour = int((start % 86400) // 3600)
    refs = []
    for r in history:
        if r["end_s"] < start and r["context"] == context and int((r["start_s"] % 86400) // 3600) // 4 == hour // 4:
            refs.append(r)
    ref = {k: [r["features"][k] for r in refs if k in r["features"]] for k in current["features"]}
    result = signature(current["features"], ref, current["uncertainties"], minimum)
    keys = [k for k in current["features"] if sum(k in r["features"] for r in refs) >= minimum]
    complete = [[r["features"][k] for k in keys] for r in refs if all(k in r["features"] for k in keys)]
    try:
        result["redundancy"] = {"keys": keys, **redundancy(complete)}
    except ValueError:
        result["redundancy"] = None
    circ = {}
    for k, v in current["features"].items():
        rr = [r for r in history if r["end_s"] < start and r["context"] == context and k in r["features"]]
        if len(rr) < 12 or len({int(r["start_s"] // 86400) for r in rr}) < 3 or len({int(r["start_s"] % 86400 // 14400) for r in rr}) < 4:
            continue
        theta = np.array([r["start_s"] % 86400 / 86400 * 2 * np.pi for r in rr])
        X = np.c_[np.ones(len(rr)), np.sin(theta), np.cos(theta)]
        if np.linalg.cond(X) > 20:
            continue
        beta = np.linalg.lstsq(X, [r["features"][k] for r in rr], rcond=None)[0]
        phase = start % 86400 / 86400 * 2 * np.pi
        pred = float(beta @ [1, np.sin(phase), np.cos(phase)])
        circ[k] = dict(predicted=pred, residual=v - pred, n=len(rr), basis="UTC 24h harmonic, not biological phase")
    result.update(
        context=context,
        reference_session_count=len(refs),
        circadian=circ,
        reference_session_ids=[r["session"] for r in refs],
        current=current["features"],
        uncertainties=current["uncertainties"],
    )
    return result


def measurement_candidates(des):
    """Rank repeat passive wearable measurements by conditional DES uncertainty."""
    keys = [k for k, v in des["features"].items() if v.get("z_se_conditional") is not None and not k.startswith("lab.")]
    if not keys:
        return {"candidates": [], "status": "insufficient estimated uncertainty"}
    var = np.array([des["features"][k]["z_se_conditional"] ** 2 for k in keys])
    candidates = []
    for i, k in enumerate(keys):
        h = np.zeros(len(keys))
        h[i] = 1
        candidates.append(dict(name="Repeat passive measurement: " + k, sensitivity=h.tolist(), noise_variance=max(var[i], 0.01), cost=1.0))
    return dict(
        candidates=rank_observations(np.diag(var), candidates, 0.1),
        status="illustrative equal-cost diagonal observation model; repeatability/noise assumptions unvalidated",
    )
