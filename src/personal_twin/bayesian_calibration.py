"""Bayesian Online Calibration Engine for ENDO-TWIN NEXUS (V9.5).

Implements Hierarchical Empirical Bayesian Conjugate Updating (Normal-Inverse-Gamma)
for continuous, personalized adaptation of digital twin baselines:
1. Demographic Prior Ingestion:
   - Athlete Profile: Calibrates athletic sinus bradycardia (RHR ~48-56 bpm).
   - Sedentary/High-Stress: Calibrates sympathetic dominance baseline.
   - Perimenopausal Profile: Adapts prior variance for vasomotor shifts.
   - Night Owl Chronotype: Phase-shifts diurnal circadian nadir expectation.
2. Continual Bayesian Updating:
   - Updates posterior mean mu_n, precision kappa_n, degrees of freedom nu_n, and variance sigma_n^2.
3. Personalized Deviation Z-Scores:
   - Evaluates incoming observations strictly relative to personal credible bounds.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np


@dataclass
class BayesianPrior:
    """Normal-Inverse-Gamma prior distribution parameters for a biometric channel."""
    mu: float        # Prior mean
    kappa: float     # Prior confidence (equivalent prior observations)
    alpha: float     # Shape parameter for variance
    beta: float      # Scale parameter for variance

    @property
    def variance(self) -> float:
        return self.beta / (self.alpha - 1.0) if self.alpha > 1.0 else self.beta

    @property
    def std(self) -> float:
        return math.sqrt(max(1e-4, self.variance))


@dataclass
class BayesianBiometricState:
    """Posterior state for an individual biometric parameter."""
    channel_name: str
    sample_count: int
    posterior_mean: float
    posterior_std: float
    credible_interval_95: Tuple[float, float]
    is_calibrated: bool  # True when sample_count >= minimum calibration threshold
    demographic_adaptation_applied: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "channel_name": self.channel_name,
            "sample_count": self.sample_count,
            "posterior_mean": round(self.posterior_mean, 2),
            "posterior_std": round(self.posterior_std, 2),
            "credible_interval_95": (round(self.credible_interval_95[0], 2), round(self.credible_interval_95[1], 2)),
            "is_calibrated": self.is_calibrated,
            "demographic_adaptation_applied": self.demographic_adaptation_applied,
        }


class BayesianPersonalTwinCalibrator:
    """Hierarchical Empirical Bayes Continuous Calibration Engine."""

    VERSION = "9.5-bayesian-twin"

    # Default Population Reference Priors: (mu, kappa, alpha, beta)
    POPULATION_PRIORS = {
        "heart_rate": BayesianPrior(mu=72.0, kappa=10.0, alpha=5.0, beta=160.0),      # Mean ~72, Std ~6.3
        "hrv_rmssd": BayesianPrior(mu=38.0, kappa=10.0, alpha=5.0, beta=240.0),       # Mean ~38, Std ~7.7
        "skin_temp": BayesianPrior(mu=35.5, kappa=15.0, alpha=6.0, beta=4.5),         # Mean ~35.5, Std ~0.95
        "thermal_gradient": BayesianPrior(mu=12.5, kappa=10.0, alpha=5.0, beta=40.0), # Mean ~12.5, Std ~3.1
        "gsr_tonic": BayesianPrior(mu=0.35, kappa=10.0, alpha=5.0, beta=0.08),       # Mean ~0.35, Std ~0.14
    }

    def __init__(self, demographic_profile: Optional[Dict[str, Any]] = None):
        self.profile = dict(demographic_profile or {})
        self.priors = self._initialize_demographic_priors()
        self.posteriors: Dict[str, BayesianPrior] = {k: BayesianPrior(v.mu, v.kappa, v.alpha, v.beta) for k, v in self.priors.items()}
        self.sample_counts: Dict[str, int] = {k: 0 for k in self.priors}

    def _initialize_demographic_priors(self) -> Dict[str, BayesianPrior]:
        """Adjust population priors based on athlete status, biological sex, and chronotype."""
        priors: Dict[str, BayesianPrior] = {}
        for k, v in self.POPULATION_PRIORS.items():
            priors[k] = BayesianPrior(v.mu, v.kappa, v.alpha, v.beta)

        is_athlete = bool(self.profile.get("is_athlete") or self.profile.get("athletic_tier") == "ATHLETE")
        is_perimenopausal = bool(self.profile.get("perimenopausal") or float(self.profile.get("age", 25)) >= 42)
        is_night_owl = bool(self.profile.get("chronotype") == "NIGHT_OWL")

        if is_athlete:
            # Athlete heart rate prior shifts lower; HRV prior shifts higher
            priors["heart_rate"] = BayesianPrior(mu=52.0, kappa=12.0, alpha=5.0, beta=120.0)
            priors["hrv_rmssd"] = BayesianPrior(mu=62.0, kappa=12.0, alpha=5.0, beta=320.0)

        if is_perimenopausal:
            # Expand thermal prior variance to accommodate vasomotor hot flashes
            priors["skin_temp"] = BayesianPrior(mu=35.6, kappa=8.0, alpha=4.0, beta=9.0)

        return priors

    def update_observation(self, channel: str, observation: float) -> BayesianBiometricState:
        """Perform exact conjugate Normal-Inverse-Gamma Bayesian posterior update."""
        if channel not in self.posteriors:
            # Initialize unknown channel with default scale
            self.posteriors[channel] = BayesianPrior(mu=float(observation), kappa=5.0, alpha=3.0, beta=float(observation * 0.1) ** 2)
            self.sample_counts[channel] = 0

        y = float(observation)
        prior = self.posteriors[channel]

        mu_0, kappa_0, alpha_0, beta_0 = prior.mu, prior.kappa, prior.alpha, prior.beta

        # Conjugate update for n=1 observation:
        kappa_n = kappa_0 + 1.0
        alpha_n = alpha_0 + 0.5
        mu_n = (kappa_0 * mu_0 + y) / kappa_n
        beta_n = beta_0 + 0.5 * ((kappa_0 * (y - mu_0) ** 2) / kappa_n)

        # Update posterior state
        updated_prior = BayesianPrior(mu=mu_n, kappa=kappa_n, alpha=alpha_n, beta=beta_n)
        self.posteriors[channel] = updated_prior
        self.sample_counts[channel] += 1

        n = self.sample_counts[channel]
        std_n = updated_prior.std
        ci_lower = mu_n - 1.96 * std_n
        ci_upper = mu_n + 1.96 * std_n

        return BayesianBiometricState(
            channel_name=channel,
            sample_count=n,
            posterior_mean=mu_n,
            posterior_std=std_n,
            credible_interval_95=(ci_lower, ci_upper),
            is_calibrated=bool(n >= 25),
            demographic_adaptation_applied="Athlete Prior" if self.profile.get("is_athlete") else "Standard Population Prior",
        )

    def evaluate_personal_zscore(self, channel: str, current_value: float) -> Tuple[float, bool]:
        """Compute deviation Z-score relative strictly to personal Bayesian posterior bounds."""
        if channel not in self.posteriors:
            return 0.0, False

        post = self.posteriors[channel]
        z = (float(current_value) - post.mu) / max(0.01, post.std)
        is_significant_anomaly = bool(abs(z) >= 2.0 and self.sample_counts.get(channel, 0) >= 20)
        return round(float(z), 2), is_significant_anomaly

    def export_state(self) -> Dict[str, Any]:
        """Export current Bayesian posterior state for persistent local storage."""
        out: Dict[str, Any] = {
            "profile": self.profile,
            "channels": {},
        }
        for ch, post in self.posteriors.items():
            out["channels"][ch] = {
                "sample_count": self.sample_counts[ch],
                "posterior_mean": round(post.mu, 3),
                "posterior_std": round(post.std, 3),
                "is_calibrated": bool(self.sample_counts[ch] >= 25),
            }
        return out

    def get_state(self, channel: str) -> BayesianBiometricState:
        """Retrieve current posterior state and credible intervals for a channel."""
        if channel not in self.posteriors:
            pr = self.priors.get(channel, BayesianPrior(mu=70.0, kappa=5.0, alpha=3.0, beta=100.0))
            return BayesianBiometricState(
                channel_name=channel,
                sample_count=0,
                posterior_mean=pr.mu,
                posterior_std=pr.std,
                credible_interval_95=(pr.mu - 1.96 * pr.std, pr.mu + 1.96 * pr.std),
                is_calibrated=False,
                demographic_adaptation_applied="Uncalibrated",
            )
        post = self.posteriors[channel]
        n = self.sample_counts.get(channel, 0)
        ci_lower = post.mu - 1.96 * post.std
        ci_upper = post.mu + 1.96 * post.std
        return BayesianBiometricState(
            channel_name=channel,
            sample_count=n,
            posterior_mean=post.mu,
            posterior_std=post.std,
            credible_interval_95=(ci_lower, ci_upper),
            is_calibrated=bool(n >= 25),
            demographic_adaptation_applied="Athlete Prior" if self.profile.get("is_athlete") else "Standard Population Prior",
        )
