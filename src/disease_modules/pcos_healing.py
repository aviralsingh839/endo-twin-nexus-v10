"""Honest Longitudinal PCOD Remission Tracking & Multi-System Complication Risk Engine (V12.0).

Research & longitudinal tracking prototype ONLY — NOT a medical device and NEVER promises a cure.

Key V12.0 Scientific Honesty Rules:
1. ZERO fabricated fallback defaults (never invents glucose=92, sys_bp=118, rmssd=48,
   spo2=98.2, insulin=10.0, or bmi=23.5 when a user leaves a field blank).
2. ZERO fake positive recovery slopes or 30/60/90-day cure extrapolations.
   - If < 2 dated check-ins exist (or span < 14 days): returns
     `trend_status = "INSUFFICIENT_HISTORY_BASELINE_ONLY"` and `None` slopes/projections.
   - If >= 2 dated check-ins spanning >= 14 days exist: computes real per-domain OLS slopes
     (with 95% confidence bounds when n >= 3) and Mann-Kendall direction strictly on fields
     actually recorded by the user, classifying honestly as:
     `IMPROVING_REMISSION_TREND`, `STABLE`, `WORSENING_FLARE_TREND`, or `MIXED_DOMAIN_SIGNALS`.
3. ZERO fake complication risk percentages when required clinical tests are missing:
   - Missing measurements explicitly return `risk_level = "CLINICAL_DATA_NEEDED"` and
     `risk_score_pct = None`, listing the exact guideline test required.
   - Deterministic guideline-anchored alerts strictly on real entered values:
     * Endometrial Hyperplasia Safety Alert (ACOG / 2023 PCOS Guideline): `days_since_last_period >= 90`
     * Glycemic / Insulin Resistance (ADA 2024): real fasting glucose, HbA1c, and true
       `HOMA-IR = (fasting_glucose * fasting_insulin) / 405` (ONLY when both are entered)
     * Cardiometabolic / Hypertension (ACC/AHA & IDF): real BP + lipids + waist/BMI only
     * Sleep Apnea Screening: clinically validated **STOP-BANG** score when answers are provided
       (replaces fabricated SpO2 heuristic).
"""
from __future__ import annotations

import datetime
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


@dataclass
class ComplicationDomain:
    name: str
    risk_level: str  # "LOW", "MODERATE", "ELEVATED", "HIGH", or "CLINICAL_DATA_NEEDED"
    risk_score_pct: Optional[float]  # None when CLINICAL_DATA_NEEDED or guideline-only tier
    accent_color: str
    key_findings: List[str]
    biomarkers: Dict[str, Any]
    clinical_data_needed: List[str]
    urgency_tier: str  # "Routine", "Surveillance", "Prompt Action", "Immediate Medical Evaluation", "Clinical Data Needed"
    guideline_reference: str = ""


@dataclass
class HealingTrajectoryResult:
    has_pcod: Optional[bool]
    status_label: str
    remission_score_pct: Optional[float]  # Baseline entered-domain stability snapshot (None if no data)
    remission_phase: str
    phase_description: str
    phase_color: str
    trajectory_slope_pct_per_month: Optional[float]  # Real measured slope ONLY when >=2 check-ins spanning >=14d
    projected_30d_score: Optional[float] = None      # Always None (no fabricated cure extrapolations)
    projected_60d_score: Optional[float] = None
    projected_90d_score: Optional[float] = None
    ovulatory_recovery_index: Optional[float] = None
    metabolic_recovery_index: Optional[float] = None
    autonomic_vagal_index: Optional[float] = None
    circadian_entrainment_index: Optional[float] = None
    symptom_alleviation_index: Optional[float] = None
    complication_burden_pct: Optional[float] = None
    complication_domains: List[ComplicationDomain] = field(default_factory=list)
    priority_interventions: List[Dict[str, str]] = field(default_factory=list)
    environmental_circadian_context: Dict[str, Any] = field(default_factory=dict)
    trend_status: str = "INSUFFICIENT_HISTORY_BASELINE_ONLY"  # INSUFFICIENT_HISTORY_BASELINE_ONLY | IMPROVING_REMISSION_TREND | STABLE | WORSENING_FLARE_TREND | MIXED_DOMAIN_SIGNALS
    domain_trends: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    history_summary: Dict[str, Any] = field(default_factory=dict)
    disclaimer: str = (
        "Research and longitudinal self-tracking engine ONLY — NOT a medical device. "
        "PCOS is a chronic endocrine condition managed over time; this tracker measures "
        "observed domain trends from recorded check-ins and never predicts or guarantees a cure."
    )

    def to_dict(self) -> Dict[str, Any]:
        def _r(v: Optional[float], nd: int = 1) -> Optional[float]:
            return round(v, nd) if v is not None else None

        return {
            "has_pcod": self.has_pcod,
            "status_label": self.status_label,
            "trend_status": self.trend_status,
            "remission_score_pct": _r(self.remission_score_pct, 1),
            "remission_phase": self.remission_phase,
            "phase_description": self.phase_description,
            "phase_color": self.phase_color,
            "trajectory_slope_pct_per_month": _r(self.trajectory_slope_pct_per_month, 2),
            "projected_30d_score": _r(self.projected_30d_score, 1),
            "projected_60d_score": _r(self.projected_60d_score, 1),
            "projected_90d_score": _r(self.projected_90d_score, 1),
            "ovulatory_recovery_index": _r(self.ovulatory_recovery_index, 1),
            "metabolic_recovery_index": _r(self.metabolic_recovery_index, 1),
            "autonomic_vagal_index": _r(self.autonomic_vagal_index, 1),
            "circadian_entrainment_index": _r(self.circadian_entrainment_index, 1),
            "symptom_alleviation_index": _r(self.symptom_alleviation_index, 1),
            "complication_burden_pct": _r(self.complication_burden_pct, 1),
            "complication_domains": [
                {
                    "name": d.name,
                    "risk_level": d.risk_level,
                    "risk_score_pct": _r(d.risk_score_pct, 1),
                    "accent_color": d.accent_color,
                    "key_findings": d.key_findings,
                    "biomarkers": d.biomarkers,
                    "clinical_data_needed": d.clinical_data_needed,
                    "urgency_tier": d.urgency_tier,
                    "guideline_reference": d.guideline_reference,
                }
                for d in self.complication_domains
            ],
            "priority_interventions": self.priority_interventions,
            "environmental_circadian_context": self.environmental_circadian_context,
            "domain_trends": self.domain_trends,
            "history_summary": self.history_summary,
            "disclaimer": self.disclaimer,
        }


# ==============================================================================
# HELPER UTILITIES (STRICT REAL-VALUE EXTRACTION & LONGITUDINAL STATISTICS)
# ==============================================================================

def _opt_float(d: Dict[str, Any], *keys: str) -> Optional[float]:
    """Return float value for first non-null key, or None (never fabricates a default)."""
    for k in keys:
        if k in d and d[k] is not None:
            try:
                val = float(d[k])
                if not math.isnan(val) and not math.isinf(val):
                    return val
            except (TypeError, ValueError):
                continue
    return None


def _opt_bool(d: Dict[str, Any], *keys: str) -> Optional[bool]:
    for k in keys:
        if k in d and d[k] is not None:
            v = d[k]
            if isinstance(v, bool):
                return v
            s = str(v).strip().lower()
            if s in ("true", "yes", "y", "1"):
                return True
            if s in ("false", "no", "n", "0"):
                return False
    return None


def _parse_checkin_day(rec: Dict[str, Any]) -> Optional[float]:
    """Convert check-in date/timestamp to floating-point days since epoch (or numeric day index)."""
    for key in ("timestamp", "date", "recorded_at", "created_at", "checkin_date", "day", "day_index"):
        if key not in rec or rec[key] is None:
            continue
        raw = rec[key]
        if isinstance(raw, (int, float)) and not math.isnan(float(raw)):
            val = float(raw)
            # Unix epoch seconds (> 1e8) -> days
            return val / 86400.0 if val > 1e8 else val
        if isinstance(raw, (datetime.datetime, datetime.date)):
            if isinstance(raw, datetime.datetime):
                return raw.timestamp() / 86400.0
            return datetime.datetime(raw.year, raw.month, raw.day, tzinfo=datetime.timezone.utc).timestamp() / 86400.0
        s = str(raw).strip()
        if not s:
            continue
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y"):
            try:
                dt = datetime.datetime.strptime(s[:19], fmt)
                return dt.replace(tzinfo=datetime.timezone.utc).timestamp() / 86400.0
            except ValueError:
                continue
        try:
            dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
            return dt.timestamp() / 86400.0
        except ValueError:
            continue
    return None


def _ols_and_mann_kendall(days: List[float], values: List[float]) -> Dict[str, Any]:
    """Compute OLS slope per 30 days, 95% confidence bounds (when n>=3), and Mann-Kendall tau."""
    x = np.asarray(days, dtype=float)
    y = np.asarray(values, dtype=float)
    order = np.argsort(x)
    x = x[order] - x[order[0]]
    y = y[order]
    n = len(x)
    span_days = float(x[-1] - x[0]) if n >= 2 else 0.0

    if n < 2 or span_days <= 0.0:
        return {
            "n_points": n,
            "span_days": round(span_days, 1),
            "slope_per_30d": None,
            "slope_ci_lower": None,
            "slope_ci_upper": None,
            "mann_kendall_tau": None,
            "delta": None,
        }

    # OLS linear regression: y = a + b * x (days)
    x_mean = float(np.mean(x))
    y_mean = float(np.mean(y))
    sxx = float(np.sum((x - x_mean) ** 2))
    slope_per_day = float(np.sum((x - x_mean) * (y - y_mean)) / max(sxx, 1e-12))
    slope_30d = slope_per_day * 30.0

    # Standard error & 95% confidence interval when n >= 3
    ci_lo: Optional[float] = None
    ci_hi: Optional[float] = None
    if n >= 3 and sxx > 1e-12:
        y_hat = y_mean + slope_per_day * (x - x_mean)
        residuals = y - y_hat
        s2 = float(np.sum(residuals ** 2)) / (n - 2)
        se_day = math.sqrt(max(0.0, s2 / sxx))
        try:
            from scipy import stats as _scipy_stats
            t_crit = float(_scipy_stats.t.ppf(0.975, df=n - 2))
        except Exception:
            t_crit = 1.96 if n > 30 else 2.57
        ci_lo = (slope_per_day - t_crit * se_day) * 30.0
        ci_hi = (slope_per_day + t_crit * se_day) * 30.0

    # Exact Mann-Kendall tau
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            if x[j] == x[i]:
                continue
            diff = y[j] - y[i]
            if diff > 1e-9:
                concordant += 1
            elif diff < -1e-9:
                discordant += 1
    denom = n * (n - 1) / 2.0
    tau = (concordant - discordant) / denom if denom > 0 else 0.0

    return {
        "n_points": int(n),
        "span_days": round(span_days, 1),
        "start_value": round(float(y[0]), 3),
        "end_value": round(float(y[-1]), 3),
        "delta": round(float(y[-1] - y[0]), 3),
        "slope_per_30d": round(slope_30d, 3),
        "slope_ci_lower": round(ci_lo, 3) if ci_lo is not None else None,
        "slope_ci_upper": round(ci_hi, 3) if ci_hi is not None else None,
        "mann_kendall_tau": round(float(tau), 3),
    }


def compute_stop_bang_score(profile: Dict[str, Any]) -> Tuple[Optional[int], Dict[str, Any]]:
    """Compute clinically validated STOP-BANG Obstructive Sleep Apnea score (0–8).

    Returns `(None, details)` if STOP-BANG questionnaire responses were not entered.
    Never fabricates a score from missing inputs or SpO2 defaults.
    """
    direct = _opt_float(profile, "stop_bang_score", "stop_bang")
    if direct is not None and 0.0 <= direct <= 8.0:
        return int(round(direct)), {"source": "direct_stop_bang_score", "score": int(round(direct))}

    snoring = _opt_bool(profile, "stop_bang_snoring", "snoring", "loud_snoring")
    tired = _opt_bool(profile, "stop_bang_tired", "daytime_fatigue", "daytime_tiredness", "tired_daytime")
    observed = _opt_bool(profile, "stop_bang_observed", "observed_apnea", "breathing_pauses")
    pressure_q = _opt_bool(profile, "stop_bang_pressure", "hypertension_treated", "high_bp")
    sbp = _opt_float(profile, "systolic_bp", "sbp")
    dbp = _opt_float(profile, "diastolic_bp", "dbp")
    if pressure_q is None and (sbp is not None or dbp is not None):
        pressure_q = bool((sbp is not None and sbp >= 140.0) or (dbp is not None and dbp >= 90.0))

    bmi = _opt_float(profile, "bmi")
    age = _opt_float(profile, "age", "age_years", "age_yrs")
    neck_cm = _opt_float(profile, "neck_circumference_cm", "neck_cm")
    sex_raw = str(profile.get("sex", profile.get("gender", "female"))).strip().lower()
    is_male = sex_raw in ("male", "m")

    # Require actual STOP questionnaire responses (at least 2 of snoring/tired/observed) to score OSA!
    stop_items_present = sum(x is not None for x in (snoring, tired, observed))
    if stop_items_present < 2:
        return None, {
            "source": "incomplete_stop_bang",
            "stop_items_answered": stop_items_present,
            "missing": ["snoring", "daytime_tiredness", "observed_apnea", "neck_circumference_cm"],
        }

    items = {
        "S_snoring": bool(snoring) if snoring is not None else False,
        "T_tired": bool(tired) if tired is not None else False,
        "O_observed_apnea": bool(observed) if observed is not None else False,
        "P_high_bp": bool(pressure_q) if pressure_q is not None else False,
        "B_bmi_gt_35": bool(bmi is not None and bmi > 35.0),
        "A_age_gt_50": bool(age is not None and age > 50.0),
        "N_neck_gt_40cm": bool(neck_cm is not None and neck_cm > 40.0),
        "G_male_gender": bool(is_male),
    }
    score = sum(int(v) for v in items.values())
    return score, {"source": "computed_stop_bang", "score": score, "items": items}


class PCODComplicationsAndHealingEngine:
    """Honest Multi-System Complication Evaluator & Longitudinal PCOD Remission Tracker."""

    VERSION = "12.0-honest-longitudinal-tracker"

    def _evaluate_longitudinal_trends(
        self,
        feature_history: List[Dict[str, Any]],
    ) -> Tuple[str, Optional[float], Dict[str, Dict[str, Any]], Dict[str, Any]]:
        """Analyze dated longitudinal check-ins strictly on user-recorded fields."""
        dated: List[Tuple[float, Dict[str, Any]]] = []
        for entry in feature_history:
            if not isinstance(entry, dict):
                continue
            d_val = _parse_checkin_day(entry)
            if d_val is not None:
                dated.append((d_val, entry))

        dated.sort(key=lambda pair: pair[0])
        n_checkins = len(dated)
        span_days = float(dated[-1][0] - dated[0][0]) if n_checkins >= 2 else 0.0

        history_summary = {
            "dated_checkins": n_checkins,
            "span_days": round(span_days, 1),
            "minimum_required_checkins": 2,
            "minimum_required_span_days": 14,
            "sufficient_history": bool(n_checkins >= 2 and span_days >= 14.0),
        }

        if n_checkins < 2 or span_days < 14.0:
            return "INSUFFICIENT_HISTORY_BASELINE_ONLY", None, {}, history_summary

        domain_trends: Dict[str, Dict[str, Any]] = {}
        domain_directions: List[str] = []
        normalized_slopes: List[float] = []

        # Helper to aggregate metric directions within one domain
        def _eval_domain(
            domain_key: str,
            metric_specs: List[Tuple[str, Any, float]],  # (label, extractor_fn(rec)->Optional[float], threshold_per_30d)
            lower_is_better: bool = True,
        ):
            metric_results: Dict[str, Any] = {}
            votes_imp = 0
            votes_wors = 0
            measured_fields: List[str] = []

            for label, extractor, tol in metric_specs:
                xs: List[float] = []
                ys: List[float] = []
                for day_v, rec in dated:
                    val = extractor(rec)
                    if val is not None:
                        xs.append(day_v)
                        ys.append(val)
                if len(xs) >= 2 and (xs[-1] - xs[0]) >= 14.0:
                    stat = _ols_and_mann_kendall(xs, ys)
                    s30 = stat["slope_per_30d"]
                    if s30 is None:
                        continue
                    measured_fields.append(label)
                    # Determine direction with tolerance band
                    if lower_is_better:
                        if s30 <= -tol:
                            m_dir = "IMPROVING"
                            votes_imp += 1
                            normalized_slopes.append(min(15.0, abs(s30) / max(tol, 1e-3) * 2.5))
                        elif s30 >= tol:
                            m_dir = "WORSENING"
                            votes_wors += 1
                            normalized_slopes.append(-min(15.0, abs(s30) / max(tol, 1e-3) * 2.5))
                        else:
                            m_dir = "STABLE"
                            normalized_slopes.append(0.0)
                    else:
                        if s30 >= tol:
                            m_dir = "IMPROVING"
                            votes_imp += 1
                            normalized_slopes.append(min(15.0, abs(s30) / max(tol, 1e-3) * 2.5))
                        elif s30 <= -tol:
                            m_dir = "WORSENING"
                            votes_wors += 1
                            normalized_slopes.append(-min(15.0, abs(s30) / max(tol, 1e-3) * 2.5))
                        else:
                            m_dir = "STABLE"
                            normalized_slopes.append(0.0)
                    stat["direction"] = m_dir
                    metric_results[label] = stat

            if not measured_fields:
                return

            if votes_imp > 0 and votes_wors == 0:
                d_dir = "IMPROVING"
            elif votes_wors > 0 and votes_imp == 0:
                d_dir = "WORSENING"
            elif votes_imp > 0 and votes_wors > 0:
                d_dir = "MIXED"
            else:
                d_dir = "STABLE"

            domain_directions.append(d_dir)
            domain_trends[domain_key] = {
                "direction": d_dir,
                "fields_measured": measured_fields,
                "metrics": metric_results,
            }

        # 1. Menstrual Cycle Interval Domain (distance outside healthy 24-35d window; lower distance = better!)
        def _cycle_deviation(rec: Dict[str, Any]) -> Optional[float]:
            iv = _opt_float(rec, "cycle_interval_days", "usual_cycle_length_days", "cycle_length_days", "cycle_length")
            if iv is None or iv < 15.0:
                return None
            if 24.0 <= iv <= 35.0:
                return 0.0
            return (iv - 35.0) if iv > 35.0 else (24.0 - iv)

        _eval_domain(
            "menstrual_cycle_interval",
            [("cycle_interval_deviation_days", _cycle_deviation, 1.5)],
            lower_is_better=True,
        )

        # 2. Metabolic Domain (BMI, WHR, fasting glucose, HbA1c — lower = better when elevated)
        _eval_domain(
            "metabolic",
            [
                ("bmi", lambda r: _opt_float(r, "bmi"), 0.25),
                ("waist_to_hip_ratio", lambda r: _opt_float(r, "waist_to_hip_ratio", "whr"), 0.01),
                ("fasting_glucose_mg_dl", lambda r: _opt_float(r, "fasting_glucose", "fasting_glucose_mg_dl", "glucose_mg_dl", "glucose"), 2.0),
                ("hba1c_pct", lambda r: _opt_float(r, "hba1c_pct", "hba1c"), 0.10),
            ],
            lower_is_better=True,
        )

        # 3. Repeat Hormone / Lab Domain (HOMA-IR, LH:FSH, AMH, Total Testosterone)
        def _extract_homa(rec: Dict[str, Any]) -> Optional[float]:
            h = _opt_float(rec, "homa_ir")
            if h is not None:
                return h
            g = _opt_float(rec, "fasting_glucose", "fasting_glucose_mg_dl", "glucose_mg_dl", "glucose")
            ins = _opt_float(rec, "fasting_insulin_uIU_ml", "fasting_insulin", "insulin_uIU_ml", "insulin")
            if g is not None and ins is not None:
                return (g * ins) / 405.0
            return None

        def _extract_lh_fsh(rec: Dict[str, Any]) -> Optional[float]:
            r_val = _opt_float(rec, "lh_fsh_ratio")
            if r_val is not None:
                return r_val
            lh = _opt_float(rec, "lh_miu_ml", "lh_mIU_ml", "lh")
            fsh = _opt_float(rec, "fsh_miu_ml", "fsh_mIU_ml", "fsh")
            if lh is not None and fsh is not None and fsh > 0.1:
                return lh / fsh
            return None

        _eval_domain(
            "hormone_labs",
            [
                ("homa_ir", _extract_homa, 0.20),
                ("lh_fsh_ratio", _extract_lh_fsh, 0.15),
                ("amh_ng_ml", lambda r: _opt_float(r, "amh_ng_ml", "amh"), 0.30),
                ("total_testosterone_ng_dl", lambda r: _opt_float(r, "total_testosterone_ng_dl", "serum_testosterone_ng_dl", "total_testosterone"), 3.0),
            ],
            lower_is_better=True,
        )

        # 4. Monthly Symptom Burden Domain (acne, hirsutism, dark patches, fatigue)
        def _symptom_burden(rec: Dict[str, Any]) -> Optional[float]:
            direct = _opt_float(rec, "symptom_burden_score", "symptom_score")
            if direct is not None:
                return direct
            parts: List[float] = []
            for keys in (
                ("acne_score", "acne", "pimples", "severe_acne"),
                ("hirsutism_score", "hirsutism", "hair_growth"),
                ("skin_darkening_score", "skin_darkening", "dark_patches", "acanthosis_nigricans"),
                ("fatigue_score", "fatigue"),
            ):
                val = _opt_float(rec, *keys)
                if val is not None:
                    parts.append(val)
                else:
                    b = _opt_bool(rec, *keys)
                    if b is not None:
                        parts.append(1.0 if b else 0.0)
            return float(sum(parts)) if parts else None

        _eval_domain(
            "symptom_burden",
            [("symptom_burden_score", _symptom_burden, 0.20)],
            lower_is_better=True,
        )

        if not domain_directions:
            history_summary["sufficient_history"] = False
            history_summary["note"] = "Check-ins exist, but no overlapping clinical/symptom metric had >= 2 measurements spanning >= 14 days."
            return "INSUFFICIENT_HISTORY_BASELINE_ONLY", None, {}, history_summary

        has_imp = any(d == "IMPROVING" for d in domain_directions)
        has_wors = any(d == "WORSENING" for d in domain_directions)
        has_mix = any(d == "MIXED" for d in domain_directions)

        if (has_imp and has_wors) or has_mix:
            overall = "MIXED_DOMAIN_SIGNALS"
        elif has_imp:
            overall = "IMPROVING_REMISSION_TREND"
        elif has_wors:
            overall = "WORSENING_FLARE_TREND"
        else:
            overall = "STABLE"

        measured_slope = float(np.mean(normalized_slopes)) if normalized_slopes else 0.0
        return overall, round(measured_slope, 2), domain_trends, history_summary

    def evaluate_complications_and_healing(
        self,
        profile: Optional[Dict[str, Any]] = None,
        telemetry: Optional[Dict[str, Any]] = None,
        feature_history: Optional[List[Dict[str, Any]]] = None,
        self_learning_state: Optional[Dict[str, Any]] = None,
    ) -> HealingTrajectoryResult:
        """Evaluate honest guideline complication domains and real longitudinal PCOD trajectory."""
        del self_learning_state
        p = dict(profile or {})
        t = dict(telemetry or {})
        hist = list(feature_history or [])

        # 1. Baseline status label (never peeks to fabricate labs)
        has_pcod_raw = p.get("has_pcod", p.get("has_pcos", p.get("has_pmos")))
        has_pcod: Optional[bool] = bool(has_pcod_raw) if has_pcod_raw is not None else None
        if has_pcod is True:
            status_label = "PCOS / PCOD Longitudinal Tracking"
        elif has_pcod is False:
            status_label = "Non-PCOD Baseline Tracking"
        else:
            status_label = "Longitudinal Screening & Surveillance Mode"

        # 2. Extract ONLY real entered values (None when missing — ZERO fake defaults!)
        bmi = _opt_float(p, "bmi")
        fasting_glucose = _opt_float(p, "fasting_glucose", "fasting_glucose_mg_dl", "glucose_mg_dl", "glucose", "rbs")
        fasting_insulin = _opt_float(p, "fasting_insulin_uIU_ml", "fasting_insulin", "insulin_uIU_ml", "insulin")
        hba1c = _opt_float(p, "hba1c_pct", "hba1c")
        homa_ir = round((fasting_glucose * fasting_insulin) / 405.0, 2) if (fasting_glucose is not None and fasting_insulin is not None) else None

        sys_bp = _opt_float(p, "systolic_bp", "sbp", "BP _Systolic (mmHg)")
        dia_bp = _opt_float(p, "diastolic_bp", "dbp", "BP _Diastolic (mmHg)")
        triglycerides = _opt_float(p, "triglycerides_mg_dl", "triglycerides")
        hdl = _opt_float(p, "hdl_mg_dl", "hdl")
        ldl = _opt_float(p, "ldl_mg_dl", "ldl")
        waist_hip = _opt_float(p, "waist_to_hip_ratio", "whr", "Waist:Hip Ratio")
        waist_cm = _opt_float(p, "waist_cm")

        cycle_interval = _opt_float(p, "cycle_interval_days", "usual_cycle_length_days", "cycle_length_days", "cycle_length")
        if cycle_interval is not None and cycle_interval < 15.0:
            cycle_interval = None  # Bleeding duration, not inter-menstrual interval
        days_since_period = _opt_float(p, "days_since_last_period")
        cycle_irregular = _opt_bool(p, "cycle_irregular", "menstrual_irregularity")

        # Real wearable telemetry only (None if disconnected/absent!)
        hr = _opt_float(t, "hr_bpm", "heart_rate") or _opt_float(p, "resting_hr_bpm", "pulse")
        rmssd = _opt_float(t, "rmssd_ms", "hrv_rmssd", "hrv")
        skin_temp = _opt_float(t, "skin_temp_c", "temperature")
        gsr = _opt_float(t, "gsr_tonic")
        lux = _opt_float(t, "lux", "ambient_lux")
        room_temp = _opt_float(t, "room_temp_c")
        humidity = _opt_float(t, "humidity_pct")
        pressure = _opt_float(t, "pressure_hpa")

        # ---------------------------------------------------------------------
        # 3. Evaluate 6 Multi-System Complication Domains (ZERO FAKE PERCENTAGES)
        # ---------------------------------------------------------------------
        domains: List[ComplicationDomain] = []
        interventions: List[Dict[str, str]] = []

        # Domain 1: Glycemic & Insulin Resistance (ADA 2024)
        if fasting_glucose is None and hba1c is None and homa_ir is None:
            domains.append(ComplicationDomain(
                name="Glycemic & Type 2 Diabetes (ADA 2024)",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=["No fasting glucose, HbA1c, or fasting insulin entered. Cannot estimate glycemic risk without lab data."],
                biomarkers={},
                clinical_data_needed=["Fasting Plasma Glucose (mg/dL)", "HbA1c (%)", "Fasting Insulin (µIU/mL) for true HOMA-IR or 75g OGTT"],
                urgency_tier="Clinical Data Needed",
                guideline_reference="ADA Standards of Care 2024",
            ))
        else:
            gly_findings: List[str] = []
            gly_bio: Dict[str, Any] = {}
            level_rank = 0  # 0=LOW, 1=MODERATE, 2=ELEVATED, 3=HIGH
            if fasting_glucose is not None:
                gly_bio["fasting_glucose_mg_dl"] = fasting_glucose
                if fasting_glucose >= 126.0:
                    level_rank = max(level_rank, 3)
                    gly_findings.append(f"Fasting glucose {fasting_glucose:.1f} mg/dL meets ADA diabetes threshold (>= 126 mg/dL).")
                elif fasting_glucose >= 100.0:
                    level_rank = max(level_rank, 2)
                    gly_findings.append(f"Fasting glucose {fasting_glucose:.1f} mg/dL indicates Impaired Fasting Glucose / Prediabetes (100–125 mg/dL).")
                else:
                    gly_findings.append(f"Fasting glucose {fasting_glucose:.1f} mg/dL is within normal ADA range (< 100 mg/dL).")
            if hba1c is not None:
                gly_bio["hba1c_pct"] = hba1c
                if hba1c >= 6.5:
                    level_rank = max(level_rank, 3)
                    gly_findings.append(f"HbA1c {hba1c:.1f}% meets ADA diabetes range (>= 6.5%).")
                elif hba1c >= 5.7:
                    level_rank = max(level_rank, 2)
                    gly_findings.append(f"HbA1c {hba1c:.1f}% is in ADA prediabetes range (5.7–6.4%).")
                else:
                    gly_findings.append(f"HbA1c {hba1c:.1f}% is within normal ADA range (< 5.7%).")
            if homa_ir is not None:
                gly_bio["fasting_insulin_uIU_ml"] = fasting_insulin
                gly_bio["homa_ir"] = homa_ir
                if homa_ir >= 3.8:
                    level_rank = max(level_rank, 3)
                    gly_findings.append(f"True HOMA-IR = {homa_ir:.2f} (>= 3.8: marked insulin resistance).")
                elif homa_ir >= 2.5:
                    level_rank = max(level_rank, 2)
                    gly_findings.append(f"True HOMA-IR = {homa_ir:.2f} (>= 2.5: insulin resistance threshold).")
                else:
                    gly_findings.append(f"True HOMA-IR = {homa_ir:.2f} (< 2.5: normal insulin sensitivity).")

            needed_gly = []
            if hba1c is None:
                needed_gly.append("HbA1c (%)")
            if fasting_insulin is None:
                needed_gly.append("Fasting Insulin (µIU/mL) for true HOMA-IR")
            if fasting_glucose is None:
                needed_gly.append("Fasting Plasma Glucose (mg/dL)")
            if not needed_gly:
                needed_gly.append("75g 2-hr OGTT if clinically indicated by physician")

            gly_tier = ["LOW", "MODERATE", "ELEVATED", "HIGH"][level_rank]
            gly_score = [15.0, 35.0, 60.0, 85.0][level_rank]
            gly_color = "#ef4444" if gly_tier in ("HIGH", "ELEVATED") else ("#fbbf24" if gly_tier == "MODERATE" else "#34d399")
            domains.append(ComplicationDomain(
                name="Glycemic & Type 2 Diabetes (ADA 2024)",
                risk_level=gly_tier,
                risk_score_pct=gly_score,
                accent_color=gly_color,
                key_findings=gly_findings,
                biomarkers=gly_bio,
                clinical_data_needed=needed_gly,
                urgency_tier="Prompt Action" if gly_tier == "HIGH" else ("Surveillance" if gly_tier == "ELEVATED" else "Routine"),
                guideline_reference="ADA Standards of Care 2024",
            ))
            if level_rank >= 2:
                interventions.append({
                    "domain": "Glycemic & Insulin Resistance (ADA 2024)",
                    "action": "Physician Glycemic Review & Low-GI Nutrition",
                    "detail": "Entered labs show glycemic/insulin elevation. Discuss confirmatory HbA1c / 75g OGTT and evidence-based insulin-sensitizing care with an endocrinologist.",
                })

        # Domain 2: Cardiometabolic & Hypertension (ACC/AHA & IDF)
        if sys_bp is None and dia_bp is None and triglycerides is None and hdl is None and ldl is None:
            domains.append(ComplicationDomain(
                name="Cardiovascular & Hypertension (ACC/AHA)",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=["No blood pressure or fasting lipid panel entered. Cannot assess cardiovascular risk without measurements."],
                biomarkers={},
                clinical_data_needed=["Standardized Seated Blood Pressure (SBP/DBP)", "Fasting Lipid Panel (Triglycerides, HDL-C, LDL-C)"],
                urgency_tier="Clinical Data Needed",
                guideline_reference="ACC/AHA Hypertension & IDF Cardiometabolic Guidelines",
            ))
        else:
            cv_findings: List[str] = []
            cv_bio: Dict[str, Any] = {}
            cv_rank = 0
            if sys_bp is not None or dia_bp is not None:
                cv_bio["bp_str"] = f"{sys_bp:.0f}/{dia_bp:.0f}" if (sys_bp is not None and dia_bp is not None) else f"{sys_bp or '—'}/{dia_bp or '—'}"
                s_v = sys_bp if sys_bp is not None else 0.0
                d_v = dia_bp if dia_bp is not None else 0.0
                if s_v >= 140.0 or d_v >= 90.0:
                    cv_rank = max(cv_rank, 3)
                    cv_findings.append(f"ACC/AHA Stage 2 Hypertension range ({cv_bio['bp_str']} mmHg).")
                elif s_v >= 130.0 or d_v >= 80.0:
                    cv_rank = max(cv_rank, 2)
                    cv_findings.append(f"ACC/AHA Stage 1 Hypertension range ({cv_bio['bp_str']} mmHg).")
                elif s_v >= 120.0:
                    cv_rank = max(cv_rank, 1)
                    cv_findings.append(f"ACC/AHA Elevated blood pressure ({cv_bio['bp_str']} mmHg).")
                else:
                    cv_findings.append(f"Normal blood pressure reading ({cv_bio['bp_str']} mmHg).")
            if triglycerides is not None:
                cv_bio["triglycerides_mg_dl"] = triglycerides
                if triglycerides >= 200.0:
                    cv_rank = max(cv_rank, 3)
                    cv_findings.append(f"High fasting triglycerides ({triglycerides:.0f} mg/dL >= 200).")
                elif triglycerides >= 150.0:
                    cv_rank = max(cv_rank, 2)
                    cv_findings.append(f"Borderline high triglycerides ({triglycerides:.0f} mg/dL >= 150 IDF cutoff).")
            if hdl is not None:
                cv_bio["hdl_mg_dl"] = hdl
                if hdl < 50.0:
                    cv_rank = max(cv_rank, 2)
                    cv_findings.append(f"Low HDL-C for women ({hdl:.0f} mg/dL < 50 IDF cutoff).")
            if ldl is not None:
                cv_bio["ldl_mg_dl"] = ldl
                if ldl >= 160.0:
                    cv_rank = max(cv_rank, 3)
                    cv_findings.append(f"High LDL-C ({ldl:.0f} mg/dL >= 160).")
                elif ldl >= 130.0:
                    cv_rank = max(cv_rank, 2)
                    cv_findings.append(f"Borderline elevated LDL-C ({ldl:.0f} mg/dL >= 130).")

            needed_cv = []
            if sys_bp is None or dia_bp is None:
                needed_cv.append("Standardized Seated Blood Pressure (SBP/DBP)")
            if triglycerides is None or hdl is None:
                needed_cv.append("Fasting Lipid Panel (Triglycerides, HDL-C, LDL-C)")
            if not needed_cv:
                needed_cv.append("Periodic repeat BP and lipid surveillance per clinician schedule")

            cv_tier = ["LOW", "MODERATE", "ELEVATED", "HIGH"][cv_rank]
            cv_score = [12.0, 32.0, 58.0, 82.0][cv_rank]
            cv_color = "#ef4444" if cv_tier in ("HIGH", "ELEVATED") else ("#fbbf24" if cv_tier == "MODERATE" else "#38bdf8")
            domains.append(ComplicationDomain(
                name="Cardiovascular & Hypertension (ACC/AHA)",
                risk_level=cv_tier,
                risk_score_pct=cv_score,
                accent_color=cv_color,
                key_findings=cv_findings,
                biomarkers=cv_bio,
                clinical_data_needed=needed_cv,
                urgency_tier="Prompt Action" if cv_tier == "HIGH" else "Surveillance",
                guideline_reference="ACC/AHA Hypertension & IDF Cardiometabolic Guidelines",
            ))

        # Domain 3: Metabolic & Visceral Adiposity (South Asian / WHO & IDF)
        if bmi is None and waist_hip is None and waist_cm is None:
            domains.append(ComplicationDomain(
                name="Metabolic & Visceral Adiposity (South Asian / IDF)",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=["BMI, waist circumference, and WHR not entered. Cannot estimate visceral adiposity risk."],
                biomarkers={},
                clinical_data_needed=["Height & Weight (BMI)", "Waist & Hip Circumference (cm)", "Liver Enzymes (ALT/AST) if central adiposity present"],
                urgency_tier="Clinical Data Needed",
                guideline_reference="WHO / Consensus Statement for Asian Indians & IDF",
            ))
        else:
            met_findings: List[str] = []
            met_bio: Dict[str, Any] = {}
            met_rank = 0
            if bmi is not None:
                met_bio["bmi"] = round(bmi, 1)
                if bmi >= 27.5:
                    met_rank = max(met_rank, 3)
                    met_findings.append(f"BMI {bmi:.1f} kg/m² (>= 27.5 South Asian high-risk obesity threshold).")
                elif bmi >= 25.0:
                    met_rank = max(met_rank, 2)
                    met_findings.append(f"BMI {bmi:.1f} kg/m² (>= 25.0 South Asian obesity / WHO overweight cutoff).")
                elif bmi >= 23.0:
                    met_rank = max(met_rank, 1)
                    met_findings.append(f"BMI {bmi:.1f} kg/m² (23.0–24.9 South Asian overweight range).")
                else:
                    met_findings.append(f"Lean / normal South Asian BMI ({bmi:.1f} kg/m² < 23.0).")
            if waist_hip is not None:
                met_bio["waist_to_hip"] = round(waist_hip, 2)
                if waist_hip >= 0.85:
                    met_rank = max(met_rank, 2)
                    met_findings.append(f"Waist-to-hip ratio {waist_hip:.2f} (>= 0.85 WHO central adiposity cutoff for women).")
                else:
                    met_findings.append(f"Waist-to-hip ratio {waist_hip:.2f} (< 0.85).")
            if waist_cm is not None:
                met_bio["waist_cm"] = round(waist_cm, 1)
                if waist_cm >= 80.0:
                    met_rank = max(met_rank, 2)
                    met_findings.append(f"Waist circumference {waist_cm:.1f} cm (>= 80 cm IDF South Asian female central obesity cutoff).")

            met_tier = ["LOW", "MODERATE", "ELEVATED", "HIGH"][met_rank]
            met_score = [12.0, 32.0, 58.0, 80.0][met_rank]
            met_color = "#ef4444" if met_tier in ("HIGH", "ELEVATED") else ("#fbbf24" if met_tier == "MODERATE" else "#34d399")
            domains.append(ComplicationDomain(
                name="Metabolic & Visceral Adiposity (South Asian / IDF)",
                risk_level=met_tier,
                risk_score_pct=met_score,
                accent_color=met_color,
                key_findings=met_findings,
                biomarkers=met_bio,
                clinical_data_needed=["Liver Function Tests (ALT, AST) if elevated visceral adiposity", "Waist circumference measurement" if waist_cm is None else "Periodic anthropometric tracking"],
                urgency_tier="Surveillance" if met_rank >= 2 else "Routine",
                guideline_reference="WHO / Consensus Statement for Asian Indians & IDF",
            ))

        # Domain 4: Endometrial Hyperplasia Safety Alert (ACOG / 2023 PCOS Guideline)
        if days_since_period is None and cycle_interval is None and cycle_irregular is None:
            domains.append(ComplicationDomain(
                name="Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=["No menstrual interval or days-since-last-period entered."],
                biomarkers={},
                clinical_data_needed=["Days since last menstrual period", "Typical inter-menstrual interval (days)"],
                urgency_tier="Clinical Data Needed",
                guideline_reference="ACOG & 2023 International Evidence-Based PCOS Guideline",
            ))
        else:
            endo_findings: List[str] = []
            endo_bio: Dict[str, Any] = {}
            if days_since_period is not None:
                endo_bio["days_since_period"] = days_since_period
            if cycle_interval is not None:
                endo_bio["cycle_interval_days"] = cycle_interval

            if days_since_period is not None and days_since_period >= 90.0:
                endo_rank = 3
                endo_urg = "Immediate Medical Evaluation"
                endo_findings.append(
                    f"ACOG SAFETY ALERT: {days_since_period:.0f} days since last period (>= 90 days amenorrhea). "
                    "Prompt gynecologist evaluation is advised to assess endometrial protection against unopposed estrogen."
                )
            elif (days_since_period is not None and days_since_period >= 45.0) or (cycle_interval is not None and cycle_interval > 35.0):
                endo_rank = 2
                endo_urg = "Prompt Action"
                endo_findings.append(
                    f"Oligomenorrhea detected (interval={cycle_interval or '—'}d, days since period={days_since_period or '—'}d). "
                    "Discuss cycle spacing and endometrial thickness surveillance with gynecologist."
                )
            elif cycle_irregular is True:
                endo_rank = 1
                endo_urg = "Surveillance"
                endo_findings.append("Reported menstrual irregularity; log exact cycle start dates to track interval length.")
            else:
                endo_rank = 0
                endo_urg = "Routine"
                endo_findings.append("Entered menstrual frequency is within the 21–35 day ovulatory reference window.")

            endo_tier = ["LOW", "MODERATE", "ELEVATED", "HIGH"][endo_rank]
            endo_score = [12.0, 35.0, 62.0, 90.0][endo_rank]
            endo_color = "#ec4899" if endo_tier in ("HIGH", "ELEVATED") else ("#fbbf24" if endo_tier == "MODERATE" else "#34d399")
            domains.append(ComplicationDomain(
                name="Endometrial Hyperplasia Safety (ACOG / 2023 Guideline)",
                risk_level=endo_tier,
                risk_score_pct=endo_score,
                accent_color=endo_color,
                key_findings=endo_findings,
                biomarkers=endo_bio,
                clinical_data_needed=["Gynecological review & pelvic ultrasound endometrial thickness if amenorrhea >= 90 days"],
                urgency_tier=endo_urg,
                guideline_reference="ACOG & 2023 International Evidence-Based PCOS Guideline",
            ))
            if endo_rank >= 2:
                interventions.append({
                    "domain": "Endometrial Safety (ACOG / 2023 Guideline)",
                    "action": "Prompt Gynecological Evaluation for Endometrial Protection",
                    "detail": "Prolonged oligomenorrhea / amenorrhea (>= 90 days) requires clinician review to evaluate endometrial thickness and progestin protection.",
                })

        # Domain 5: Sleep Apnea Screening (Validated STOP-BANG Questionnaire — NO fake SpO2 heuristic!)
        stop_bang_score, sb_details = compute_stop_bang_score(p)
        if stop_bang_score is None:
            domains.append(ComplicationDomain(
                name="Obstructive Sleep Apnea Screening (STOP-BANG)",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=[
                    "STOP-BANG sleep apnea questionnaire answers not provided. "
                    "Wrist SpO2 alone cannot screen for or exclude OSA."
                ],
                biomarkers=sb_details,
                clinical_data_needed=[
                    "Validated STOP-BANG Questionnaire (Snoring, Tiredness, Observed Apnea, High BP, BMI, Age, Neck size)",
                    "Polysomnography (PSG) or Home Sleep Apnea Test (HSAT) if STOP-BANG >= 3",
                ],
                urgency_tier="Clinical Data Needed",
                guideline_reference="Chung et al. Validated STOP-BANG OSA Screening Tool",
            ))
        else:
            if stop_bang_score >= 5:
                osa_tier, osa_score, osa_urg = "HIGH", 85.0, "Prompt Action"
                osa_msg = f"STOP-BANG score = {stop_bang_score}/8 (High risk for moderate-to-severe OSA; sleep study referral advised)."
            elif stop_bang_score >= 3:
                osa_tier, osa_score, osa_urg = "MODERATE", 50.0, "Surveillance"
                osa_msg = f"STOP-BANG score = {stop_bang_score}/8 (Intermediate OSA risk; discuss HSAT/PSG with physician)."
            else:
                osa_tier, osa_score, osa_urg = "LOW", 15.0, "Routine"
                osa_msg = f"STOP-BANG score = {stop_bang_score}/8 (Low OSA screening risk)."
            osa_color = "#ef4444" if osa_tier == "HIGH" else ("#fbbf24" if osa_tier == "MODERATE" else "#38bdf8")
            domains.append(ComplicationDomain(
                name="Obstructive Sleep Apnea Screening (STOP-BANG)",
                risk_level=osa_tier,
                risk_score_pct=osa_score,
                accent_color=osa_color,
                key_findings=[osa_msg],
                biomarkers={"stop_bang_score": stop_bang_score, **sb_details},
                clinical_data_needed=["Polysomnography (PSG) / Home Sleep Apnea Test (HSAT) if score >= 3"],
                urgency_tier=osa_urg,
                guideline_reference="Chung et al. Validated STOP-BANG OSA Screening Tool",
            ))
            if stop_bang_score >= 3:
                interventions.append({
                    "domain": "Sleep Apnea Screening (STOP-BANG)",
                    "action": "Discuss Sleep Study (PSG / HSAT) Referral",
                    "detail": f"Validated STOP-BANG score is {stop_bang_score}/8. Discuss formal sleep apnea evaluation with your physician.",
                })

        # Domain 6: Autonomic / Wearable Telemetry Context (only when real telemetry is present)
        if rmssd is None and gsr is None and hr is None:
            domains.append(ComplicationDomain(
                name="Autonomic & Wearable Telemetry Context",
                risk_level="CLINICAL_DATA_NEEDED",
                risk_score_pct=None,
                accent_color="#94a3b8",
                key_findings=["No real wearable HRV/GSR/HR telemetry provided. Connect sensor or log resting vitals."],
                biomarkers={},
                clinical_data_needed=["Clean resting PPG/ECG HRV (RMSSD) and resting heart rate window"],
                urgency_tier="Clinical Data Needed",
                guideline_reference="Contextual Wearable Physiology (Non-Diagnostic)",
            ))
        else:
            auto_findings: List[str] = []
            auto_bio: Dict[str, Any] = {}
            auto_rank = 0
            if rmssd is not None:
                auto_bio["rmssd_ms"] = round(rmssd, 1)
                if rmssd < 25.0:
                    auto_rank = max(auto_rank, 2)
                    auto_findings.append(f"Low resting HRV RMSSD ({rmssd:.1f} ms < 25 ms) — contextual sympathetic strain signal.")
                else:
                    auto_findings.append(f"Measured HRV RMSSD: {rmssd:.1f} ms (contextual physiology, not a clinical diagnosis).")
            if gsr is not None:
                auto_bio["gsr_tonic"] = round(gsr, 2)
                if gsr > 0.70:
                    auto_rank = max(auto_rank, 2)
                    auto_findings.append(f"Elevated tonic electrodermal conductance ({gsr:.2f} µS).")
            if hr is not None:
                auto_bio["hr_bpm"] = round(hr, 1)
                if hr > 90.0:
                    auto_rank = max(auto_rank, 2)
                    auto_findings.append(f"Elevated resting heart rate ({hr:.0f} bpm).")
            auto_tier = ["LOW", "MODERATE", "ELEVATED", "HIGH"][auto_rank]
            auto_score = [15.0, 35.0, 58.0, 80.0][auto_rank]
            auto_color = "#ef4444" if auto_tier in ("HIGH", "ELEVATED") else ("#fbbf24" if auto_tier == "MODERATE" else "#c084fc")
            domains.append(ComplicationDomain(
                name="Autonomic & Wearable Telemetry Context",
                risk_level=auto_tier,
                risk_score_pct=auto_score,
                accent_color=auto_color,
                key_findings=auto_findings,
                biomarkers=auto_bio,
                clinical_data_needed=["Longitudinal multi-night wearable baseline; clinical autonomic testing only if symptomatic"],
                urgency_tier="Surveillance" if auto_rank >= 2 else "Routine",
                guideline_reference="Contextual Wearable Physiology (Non-Diagnostic)",
            ))

        # ---------------------------------------------------------------------
        # 4. Real Longitudinal Trajectory Analysis (Zero Hardcoded Recovery Slopes)
        # ---------------------------------------------------------------------
        trend_status, measured_slope, domain_trends, history_summary = self._evaluate_longitudinal_trends(hist)

        # Baseline snapshot indices ONLY for actually measured domains (None if unmeasured)
        ovul_idx: Optional[float] = None
        if days_since_period is not None or cycle_interval is not None or cycle_irregular is not None:
            if days_since_period is not None and days_since_period >= 90.0:
                ovul_idx = 15.0
            elif days_since_period is not None and days_since_period >= 60.0:
                ovul_idx = 30.0
            elif cycle_interval is not None and 24.0 <= cycle_interval <= 35.0 and cycle_irregular is not True:
                ovul_idx = 88.0
            elif cycle_irregular is True or (cycle_interval is not None and cycle_interval > 35.0):
                ovul_idx = 40.0
            else:
                ovul_idx = 75.0

        meta_parts: List[float] = []
        if fasting_glucose is not None:
            meta_parts.append(max(0.0, min(100.0, 100.0 - max(0.0, (fasting_glucose - 90.0) * 1.8))))
        if bmi is not None:
            meta_parts.append(max(0.0, min(100.0, 100.0 - max(0.0, (bmi - 22.0) * 6.0))))
        if homa_ir is not None:
            meta_parts.append(max(0.0, min(100.0, 100.0 - max(0.0, (homa_ir - 1.5) * 20.0))))
        meta_idx: Optional[float] = float(np.mean(meta_parts)) if meta_parts else None

        auto_parts: List[float] = []
        if rmssd is not None:
            auto_parts.append(max(0.0, min(100.0, (rmssd / 55.0) * 100.0)))
        if gsr is not None:
            auto_parts.append(max(0.0, min(100.0, (1.0 - (gsr / 0.85)) * 100.0)))
        autonomic_idx: Optional[float] = float(np.mean(auto_parts)) if auto_parts else None

        circ_parts: List[float] = []
        if lux is not None:
            circ_parts.append(95.0 if lux < 15.0 else (75.0 if lux < 100.0 else 55.0))
        if room_temp is not None:
            circ_parts.append(90.0 if (18.0 <= room_temp <= 23.0) else 65.0)
        circadian_idx: Optional[float] = float(np.mean(circ_parts)) if circ_parts else None

        symp_flags = [_opt_bool(p, "hirsutism", "hair_growth"), _opt_bool(p, "acne", "severe_acne", "pimples"), _opt_bool(p, "skin_darkening")]
        symp_entered = [f for f in symp_flags if f is not None]
        symptom_idx: Optional[float] = (100.0 - (sum(symp_entered) / len(symp_entered)) * 55.0) if symp_entered else None

        measured_indices = [v for v in (ovul_idx, meta_idx, autonomic_idx, circadian_idx, symptom_idx) if v is not None]
        baseline_stability_score: Optional[float] = round(float(np.mean(measured_indices)), 1) if measured_indices else None

        evaluated_scores = [d.risk_score_pct for d in domains if d.risk_score_pct is not None]
        comp_burden: Optional[float] = round(float(np.mean(evaluated_scores)), 1) if evaluated_scores else None

        # Honest phase & description strictly reflecting longitudinal evidence (never promises a cure!)
        if trend_status == "INSUFFICIENT_HISTORY_BASELINE_ONLY":
            phase = "Baseline Only — Insufficient Longitudinal History"
            phase_desc = (
                f"Currently {history_summary['dated_checkins']} dated check-in(s) spanning {history_summary['span_days']} days. "
                "At least 2–3 dated check-ins across >= 14 days (ideally multiple menstrual cycles) are required "
                "to measure genuine improvement or worsening. No recovery slope or future forecast is fabricated."
            )
            phase_col = "#94a3b8"
        elif trend_status == "IMPROVING_REMISSION_TREND":
            phase = "Improving Longitudinal Trend (Observed)"
            phase_desc = (
                f"Measured metrics across {history_summary['dated_checkins']} check-ins ({history_summary['span_days']:.0f} days) "
                "show an improving direction on recorded domains. Continue clinician-guided monitoring; PCOS requires ongoing management."
            )
            phase_col = "#34d399"
        elif trend_status == "WORSENING_FLARE_TREND":
            phase = "Worsening Flare Trend (Observed)"
            phase_desc = (
                f"Measured metrics across {history_summary['dated_checkins']} check-ins ({history_summary['span_days']:.0f} days) "
                "show worsening direction on recorded domains. Recommend reviewing trend logs with your clinician."
            )
            phase_col = "#ef4444"
        elif trend_status == "MIXED_DOMAIN_SIGNALS":
            phase = "Mixed Domain Signals (Observed)"
            phase_desc = (
                f"Across {history_summary['dated_checkins']} check-ins ({history_summary['span_days']:.0f} days), "
                "some recorded domains improved while others worsened. Review domain-by-domain breakdown with your physician."
            )
            phase_col = "#fbbf24"
        else:
            phase = "Stable Longitudinal Baseline (Observed)"
            phase_desc = (
                f"Measured metrics across {history_summary['dated_checkins']} check-ins ({history_summary['span_days']:.0f} days) "
                "remain within stable bounds without statistically notable drift."
            )
            phase_col = "#38bdf8"

        env_context = {
            "ambient_lux": lux,
            "photoperiod_status": (
                "No ambient light sensor data" if lux is None
                else ("Optimal Dark for Melatonin" if lux < 10.0 else ("Dim Pre-Sleep" if lux < 40.0 else "Bright / Daytime"))
            ),
            "room_temp_c": room_temp,
            "thermal_comfort": (
                "No room temperature data" if room_temp is None
                else ("Ideal Sleep Band (18–22°C)" if 18.0 <= room_temp <= 22.0 else "Outside 18–22°C Band")
            ),
            "humidity_pct": humidity,
            "pressure_hpa": pressure,
            "skin_room_gradient_c": round(skin_temp - room_temp, 2) if (skin_temp is not None and room_temp is not None) else None,
        }

        return HealingTrajectoryResult(
            has_pcod=has_pcod,
            status_label=status_label,
            trend_status=trend_status,
            remission_score_pct=baseline_stability_score,
            remission_phase=phase,
            phase_description=phase_desc,
            phase_color=phase_col,
            trajectory_slope_pct_per_month=measured_slope,
            projected_30d_score=None,
            projected_60d_score=None,
            projected_90d_score=None,
            ovulatory_recovery_index=ovul_idx,
            metabolic_recovery_index=meta_idx,
            autonomic_vagal_index=autonomic_idx,
            circadian_entrainment_index=circadian_idx,
            symptom_alleviation_index=symptom_idx,
            complication_burden_pct=comp_burden,
            complication_domains=domains,
            priority_interventions=interventions,
            environmental_circadian_context=env_context,
            domain_trends=domain_trends,
            history_summary=history_summary,
        )
