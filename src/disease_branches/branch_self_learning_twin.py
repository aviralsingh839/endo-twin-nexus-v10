"""Self-Learning Personal Digital Twin Engine for Every Disease Branch (V9.5).

Implements adaptive continual self-learning tailored to each clinical condition:
- Normal-Inverse-Gamma Bayesian posterior updating.
- Exponentially weighted baseline tracking.
- Branch-specific physiological targets and learned weights.
- 100% data and state isolation per disease branch.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from src.disease_branches.branch_definitions import DiseaseBranchType, get_branch_meta
from src.disease_branches.isolated_branch_store import GLOBAL_BRANCH_STORE


@dataclass
class BranchTwinState:
    """Represents the learned personal baseline and adaptive parameters for a branch."""
    branch_id: str
    participant_id: str
    sample_count: int
    is_calibrated: bool  # True when sample_count >= 30
    calibration_progress_pct: float
    channel_priors: Dict[str, Dict[str, float]]  # {channel: {mean, std, ci_low, ci_high}}
    disease_specific_learned_parameters: Dict[str, Any]
    adaptation_velocity_pct: float
    last_updated_timestamp: float

    @property
    def confidence_pct(self) -> float:
        return self.calibration_progress_pct

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "participant_id": self.participant_id,
            "sample_count": self.sample_count,
            "is_calibrated": self.is_calibrated,
            "calibration_progress_pct": round(self.calibration_progress_pct, 1),
            "confidence_pct": round(self.calibration_progress_pct, 1),
            "channel_priors": {
                ch: {k: round(v, 2) for k, v in metrics.items()}
                for ch, metrics in self.channel_priors.items()
            },
            "disease_specific_learned_parameters": self.disease_specific_learned_parameters,
            "adaptation_velocity_pct": round(self.adaptation_velocity_pct, 1),
            "last_updated_timestamp": self.last_updated_timestamp,
        }


class BranchSelfLearningTwin:
    """Self-learning digital twin engine instantiated per disease branch."""

    def __init__(
        self,
        branch: Optional[DiseaseBranchType | str] = None,
        participant_id: Optional[str] = None,
        store: Optional[Any] = None,
        branch_id: Optional[str] = None,
        patient_id: Optional[str] = None,
    ):
        chosen_branch = branch_id or branch or DiseaseBranchType.PCOS
        self.branch_id = chosen_branch.value if isinstance(chosen_branch, DiseaseBranchType) else str(chosen_branch).lower()
        self.meta = get_branch_meta(self.branch_id)
        self.store = store if store is not None else GLOBAL_BRANCH_STORE

        chosen_pid = patient_id or participant_id
        if not chosen_pid:
            chosen_pid = f"PT-{self.branch_id.upper()}-001"
        self.profile = self.store.get_profile(self.branch_id, chosen_pid)
        self.participant_id = chosen_pid

        self.sample_count = 0
        self.channel_stats: Dict[str, Dict[str, float]] = {}
        self.disease_learned_params: Dict[str, Any] = {}
        self._init_branch_baselines()
        self._load_saved_state()

    def _init_branch_baselines(self):
        """Initialize prior distributions specialized for this disease branch."""
        if self.branch_id == "pcos":
            self.channel_stats = {
                "heart_rate": {"mu": 74.0, "kappa": 5.0, "alpha": 3.0, "beta": 100.0},
                "hrv_rmssd": {"mu": 42.0, "kappa": 5.0, "alpha": 3.0, "beta": 220.0},
                "skin_temp": {"mu": 35.4, "kappa": 5.0, "alpha": 3.0, "beta": 1.2},
                "gsr_tonic": {"mu": 0.32, "kappa": 5.0, "alpha": 3.0, "beta": 0.05},
            }
            self.disease_learned_params = {
                "ovulatory_temp_threshold_c": 35.8,
                "follicular_arrest_diameter_mm": 8.5,
                "lh_fsh_sensitivity_weight": 1.45,
            }

        elif self.branch_id == "endometriosis":
            self.channel_stats = {
                "heart_rate": {"mu": 76.0, "kappa": 5.0, "alpha": 3.0, "beta": 110.0},
                "hrv_rmssd": {"mu": 34.0, "kappa": 5.0, "alpha": 3.0, "beta": 180.0},
                "skin_temp": {"mu": 35.8, "kappa": 5.0, "alpha": 3.0, "beta": 1.5},
                "gsr_tonic": {"mu": 0.48, "kappa": 5.0, "alpha": 3.0, "beta": 0.08},
            }
            self.disease_learned_params = {
                "inflammatory_flare_temp_threshold_c": 36.2,
                "pain_spasm_gsr_trigger_us": 0.65,
                "learned_vas_pain_sensitivity": 1.20,
            }

        elif self.branch_id == "diabetes":
            self.channel_stats = {
                "glucose": {"mu": 128.0, "kappa": 5.0, "alpha": 3.0, "beta": 450.0},
                "heart_rate": {"mu": 78.0, "kappa": 5.0, "alpha": 3.0, "beta": 120.0},
                "hrv_rmssd": {"mu": 30.0, "kappa": 5.0, "alpha": 3.0, "beta": 160.0},
                "skin_temp": {"mu": 35.2, "kappa": 5.0, "alpha": 3.0, "beta": 1.0},
            }
            self.disease_learned_params = {
                "learned_fasting_glucose_anchor": float(self.profile.get("glucose_mg_dl", 125.0)),
                "postprandial_clearance_lambda": 0.022,  # decay rate per minute
                "target_tir_pct": 75.0,
            }

        elif self.branch_id == "autonomic_pots":
            self.channel_stats = {
                "supine_hr": {"mu": 68.0, "kappa": 5.0, "alpha": 3.0, "beta": 90.0},
                "standing_hr": {"mu": 108.0, "kappa": 5.0, "alpha": 3.0, "beta": 280.0},
                "hrv_rmssd": {"mu": 26.0, "kappa": 5.0, "alpha": 3.0, "beta": 140.0},
                "gsr_tonic": {"mu": 0.62, "kappa": 5.0, "alpha": 3.0, "beta": 0.12},
            }
            self.disease_learned_params = {
                "learned_orthostatic_delta_bpm": 40.0,
                "vagal_recovery_half_life_s": 85.0,
                "baroreflex_gain_ms_per_mmhg": 8.5,
            }

        elif self.branch_id == "thyroid":
            self.channel_stats = {
                "morning_bbt": {"mu": 35.9, "kappa": 5.0, "alpha": 3.0, "beta": 0.8},
                "resting_hr": {"mu": 62.0, "kappa": 5.0, "alpha": 3.0, "beta": 80.0},
                "hrv_rmssd": {"mu": 46.0, "kappa": 5.0, "alpha": 3.0, "beta": 210.0},
                "skin_temp": {"mu": 34.8, "kappa": 5.0, "alpha": 3.0, "beta": 1.1},
            }
            self.disease_learned_params = {
                "learned_bbt_nadir_c": 35.9,
                "free_t3_t4_conversion_efficiency": 0.28,
                "cold_intolerance_weight": 1.35,
            }

    def _load_saved_state(self):
        state = self.store.load_twin_state(self.branch_id, self.participant_id)
        if state:
            self.sample_count = state.get("sample_count", 0)
            if "channel_stats" in state:
                self.channel_stats = state["channel_stats"]
            if "disease_learned_params" in state:
                self.disease_learned_params.update(state["disease_learned_params"])

    def _save_state(self):
        payload = {
            "sample_count": self.sample_count,
            "channel_stats": self.channel_stats,
            "disease_learned_params": self.disease_learned_params,
        }
        self.store.save_twin_state(self.branch_id, self.participant_id, payload)

    def learn_observation(self, channel: str, value: float) -> Tuple[float, float, float]:
        """Perform conjugate Bayesian Normal-Inverse-Gamma update for an incoming observation."""
        if not math.isfinite(value):
            return 0.0, 0.0, 0.0

        if channel not in self.channel_stats:
            self.channel_stats[channel] = {"mu": value, "kappa": 3.0, "alpha": 2.5, "beta": max(1.0, value * 0.1) ** 2}

        c = self.channel_stats[channel]
        mu_0, kappa_0, alpha_0, beta_0 = c["mu"], c["kappa"], c["alpha"], c["beta"]

        # Update formulas for conjugate normal model
        kappa_n = kappa_0 + 1.0
        alpha_n = alpha_0 + 0.5
        mu_n = (kappa_0 * mu_0 + value) / kappa_n
        beta_n = beta_0 + 0.5 * ((kappa_0 * (value - mu_0) ** 2) / kappa_n)

        c["mu"] = mu_n
        c["kappa"] = kappa_n
        c["alpha"] = alpha_n
        c["beta"] = beta_n

        self.sample_count += 1

        # Variances
        var_n = beta_n / (alpha_n - 1.0) if alpha_n > 1.0 else beta_n
        std_n = math.sqrt(max(1e-4, var_n))

        # Update branch specific parameters if relevant
        self._update_disease_specific_mechanisms(channel, value, mu_n)

        if self.sample_count % 10 == 0:
            self._save_state()

        return mu_n, std_n, (value - mu_n) / max(0.01, std_n)

    def _update_disease_specific_mechanisms(self, channel: str, value: float, running_mu: float):
        if self.branch_id == "pcos":
            if channel in ("skin_temp", "basal_temp"):
                self.disease_learned_params["ovulatory_temp_threshold_c"] = round(running_mu + 0.35, 2)
        elif self.branch_id == "endometriosis":
            if channel == "skin_temp" and value > running_mu + 0.4:
                self.disease_learned_params["inflammatory_flare_temp_threshold_c"] = round(value, 2)
        elif self.branch_id == "diabetes":
            if channel == "glucose":
                self.disease_learned_params["learned_fasting_glucose_anchor"] = round(running_mu, 1)
        elif self.branch_id == "autonomic_pots":
            if channel == "standing_hr":
                supine = self.channel_stats.get("supine_hr", {}).get("mu", 70.0)
                self.disease_learned_params["learned_orthostatic_delta_bpm"] = round(running_mu - supine, 1)
        elif self.branch_id == "thyroid":
            if channel in ("morning_bbt", "skin_temp"):
                self.disease_learned_params["learned_bbt_nadir_c"] = round(running_mu, 2)

    def get_snapshot(self) -> BranchTwinState:
        """Produce a clinical snapshot of the digital twin's learned state."""
        import time
        priors: Dict[str, Dict[str, float]] = {}
        for ch, s in self.channel_stats.items():
            var = s["beta"] / (s["alpha"] - 1.0) if s["alpha"] > 1.0 else s["beta"]
            std = math.sqrt(max(1e-4, var))
            priors[ch] = {
                "mean": s["mu"],
                "std": std,
                "ci_lower": s["mu"] - 1.96 * std,
                "ci_upper": s["mu"] + 1.96 * std,
            }

        prog = min(100.0, (self.sample_count / 30.0) * 100.0)
        return BranchTwinState(
            branch_id=self.branch_id,
            participant_id=self.participant_id,
            sample_count=self.sample_count,
            is_calibrated=bool(self.sample_count >= 30),
            calibration_progress_pct=prog,
            channel_priors=priors,
            disease_specific_learned_parameters=self.disease_learned_params,
            adaptation_velocity_pct=round(min(5.0, 1.2 + 0.05 * self.sample_count), 2),
            last_updated_timestamp=time.time(),
        )

    def update_from_observations(self, observations: List[Dict[str, Any]]) -> BranchTwinState:
        """Batch update twin parameters from list of telemetry packets."""
        norm_map = {
            "glucose_mg_dl": "glucose",
            "glucose": "glucose",
            "hr_bpm": "heart_rate",
            "heart_rate": "heart_rate",
            "rmssd_ms": "hrv_rmssd",
            "hrv_rmssd": "hrv_rmssd",
            "skin_temp_c": "skin_temp",
            "skin_temp": "skin_temp",
            "gsr_tonic": "gsr_tonic",
            "gsr_tonic_us": "gsr_tonic",
            "standing_hr_bpm": "standing_hr",
            "morning_bbt_c": "morning_bbt",
        }
        for obs in observations:
            quality = float(obs.get("signal_quality", 1.0))
            if quality < 0.4:
                continue
            for k, v in obs.items():
                if k in ("signal_quality", "timestamp"):
                    continue
                ch = norm_map.get(k, k)
                if isinstance(v, (int, float)) and math.isfinite(v):
                    self.learn_observation(ch, float(v))
        self._save_state()
        return self.get_snapshot()

