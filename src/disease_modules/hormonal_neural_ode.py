"""Educational Mechanistic HPO-Axis ODE Simulator (RK4) for ENDO-TWIN NEXUS (V12.0).

IMPORTANT SCIENTIFIC DISCLAIMER:
This module is an **educational mechanistic mathematical simulator** (7-state RK4 ODE),
NOT a trained neural network and NOT clinically assimilated against longitudinal patient
hormone assays (such as PhysioNet `mcPHASES` LH/E3G/PdG time series). Outputs illustrate
theoretical Hypothalamic-Pituitary-Ovarian (HPO) axis feedback dynamics and must NOT be
used to diagnose ovulation or guide clinical fertility decisions.

Continuous 7-State Coupled Physiological Model (Zero Discrete Healthy/PCOS Switches):
1. GnRH Hypothalamic Pulse Generator — smoothly accelerated by hyperinsulinemia,
   sympathetic stress, and hyperandrogenic impairment of progesterone negative feedback.
2. Pituitary LH & FSH Pulsatile Decoding — faster GnRH pulses favor LH; slower GnRH
   pulses favor FSH (nonlinear gonadotrope pulse-frequency decoder).
3. Ovarian Theca Steroidogenesis — insulin acts continuously as a co-gonadotropin
   sensitizing theca cells to LH-driven androgen synthesis.
4. Granulosa Aromatase & Estradiol (E2) — follicle-size dependent estradiol synthesis
   with smooth metabolic/insulin attenuation.
5. Antral Follicular Growth vs. Arrest — driven by FSH, smoothly opposed by elevated
   LH:FSH ratio and intra-ovarian androgen excess.
6. Mid-Cycle LH Surge & Corpus Luteum Progesterone (P4) — triggered continuously when
   mature follicle estradiol reaches positive-feedback threshold.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np


@dataclass
class HormonalSimulationResult:
    """Simulation trajectory of the HPO axis over a 30-day window (educational mechanistic model)."""
    days: List[float]
    gnrh_pulse_rate: List[float]           # pulses / 24h
    lh_concentration: List[float]          # mIU/mL
    fsh_concentration: List[float]         # mIU/mL
    estradiol_concentration: List[float]   # pg/mL
    progesterone_concentration: List[float]  # ng/mL
    androgen_concentration: List[float]    # ng/dL
    dominant_follicle_diameter_mm: List[float]  # mm (simulated rupture at >= 17.5 mm)
    ovulation_occurred: bool
    ovulation_day: Optional[float]
    follicular_arrest_detected: bool       # True if arrested at <= 9.5 mm without surge
    mean_lh_fsh_ratio: float
    theca_hyperplasia_index: float         # 0 - 100% educational mechanistic index
    mechanistic_explanation: str
    calculation_time_ms: float = 0.0
    model_disclaimer: str = (
        "Educational mechanistic HPO-axis RK4 ODE simulator (unassimilated with longitudinal "
        "patient hormone assays). Not a clinical diagnostic or ovulation test."
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "days": [round(d, 1) for d in self.days],
            "gnrh_pulse_rate": [round(x, 2) for x in self.gnrh_pulse_rate],
            "lh_concentration": [round(x, 2) for x in self.lh_concentration],
            "fsh_concentration": [round(x, 2) for x in self.fsh_concentration],
            "estradiol_concentration": [round(x, 1) for x in self.estradiol_concentration],
            "progesterone_concentration": [round(x, 2) for x in self.progesterone_concentration],
            "androgen_concentration": [round(x, 1) for x in self.androgen_concentration],
            "dominant_follicle_diameter_mm": [round(x, 2) for x in self.dominant_follicle_diameter_mm],
            "ovulation_occurred": self.ovulation_occurred,
            "ovulation_day": round(self.ovulation_day, 1) if self.ovulation_day is not None else None,
            "follicular_arrest_detected": self.follicular_arrest_detected,
            "mean_lh_fsh_ratio": round(self.mean_lh_fsh_ratio, 2),
            "theca_hyperplasia_index": round(self.theca_hyperplasia_index, 1),
            "mechanistic_explanation": self.mechanistic_explanation,
            "model_disclaimer": self.model_disclaimer,
            "calculation_time_ms": round(self.calculation_time_ms, 2),
        }


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


class MechanisticHPOAxisODESimulator:
    """Continuous 7-State Educational Mechanistic HPO-Axis ODE Simulator (RK4).

    Uses one unified continuous differential equation system driven smoothly by
    physiological parameters (insulin, stress, aromatase, BMI, and initial LH/FSH/T).
    Contains ZERO discrete `if is_healthy:` branches.
    """

    DISPLAY_NAME = "Educational Mechanistic HPO-Axis ODE Simulator (RK4)"
    VERSION = "12.0-continuous-mechanistic-hpo-ode"

    def __init__(self, step_size_days: float = 0.25):
        self.dt = float(step_size_days)

    def _ode_derivatives(
        self,
        t: float,
        state: np.ndarray,
        insulin_level: float,
        stress_level: float,
        aromatase_factor: float,
        ovulated_at: Optional[float] = None,
    ) -> np.ndarray:
        """Evaluate unified continuous 7-state HPO-axis ODE derivatives.

        state vector:
        0: GnRH pulse frequency (pulses/day)
        1: LH (mIU/mL)
        2: FSH (mIU/mL)
        3: Estradiol E2 (pg/mL)
        4: Progesterone P4 (ng/mL)
        5: Androgen T (ng/dL)
        6: Dominant Follicle Diameter (mm)
        """
        gnrh, lh, fsh, e2, p4, t_androg, foll_diam = state

        # Smooth physiological sigmoids (continuous, zero discrete label switching)
        sigma_ins = _sigmoid(0.28 * (insulin_level - 13.0))
        sigma_androg = _sigmoid(0.10 * (t_androg - 48.0))
        g_rapid = _sigmoid(0.42 * (gnrh - 13.2))

        # 1. GnRH Pulse Generator Dynamics
        # Accelerated continuously by insulin, sympathetic stress, and hyperandrogenemia;
        # slowed continuously by luteal progesterone negative feedback.
        p4_brake = 1.0 + (p4 / 2.6) ** 2
        gnrh_drive = (
            9.2
            + 5.8 * sigma_ins
            + 0.08 * max(0.0, stress_level - 15.0)
            + 4.4 * sigma_androg
        )
        gnrh_target = gnrh_drive / p4_brake
        d_gnrh = 1.15 * (gnrh_target - gnrh)

        # 2. Pituitary LH Dynamics (rapid GnRH pulses selectively boost LH)
        lh_basal = (0.16 + 0.29 * g_rapid) * gnrh
        # Smooth positive feedback LH surge when mature follicle E2 rises with low P4
        surge_gate = _sigmoid(0.08 * (e2 - 145.0)) / (1.0 + (p4 / 1.6) ** 3)
        lh_surge = 36.0 * surge_gate if (ovulated_at is None and foll_diam >= 14.0) else 0.0
        d_lh = lh_basal + lh_surge - 0.35 * lh

        # 3. Pituitary FSH Dynamics (slower GnRH favors FSH; E2 & inhibin suppress FSH)
        fsh_stim = (0.44 - 0.11 * g_rapid) * (18.0 / (1.0 + 0.05 * gnrh))
        fsh_inhibition = 1.0 + 0.011 * e2 + 0.052 * foll_diam
        d_fsh = (fsh_stim / fsh_inhibition) - 0.27 * fsh

        # 4. Dominant Follicle Growth vs. Hyperandrogenic/LH Arrest (continuous)
        lh_fsh_ratio = lh / max(1.0, fsh)
        if ovulated_at is None and foll_diam < 21.0:
            growth_fsh = 0.35 * max(0.0, fsh - 3.2)
            arrest_drive = (
                0.30 * max(0.0, lh_fsh_ratio - 1.55)
                + 0.015 * max(0.0, t_androg - 45.0)
            )
            d_foll = growth_fsh - arrest_drive
            # Soft stabilization in the 5-8mm pre-antral arrest basin when arrest dominates
            if foll_diam > 5.5 and arrest_drive > growth_fsh:
                d_foll = -0.06 * (foll_diam - 6.5)
        else:
            # Post-ovulatory luteinization / follicular collapse
            d_foll = -0.18 * (foll_diam - 4.0)

        # 5. Granulosa Estradiol (E2) Dynamics
        e2_production = 0.88 * (max(2.0, foll_diam) ** 1.75) * max(0.25, fsh / 5.0) * aromatase_factor
        d_e2 = 0.40 * (e2_production - e2)

        # 6. Corpus Luteum Progesterone (P4) Dynamics (continuous luteal phase following rupture)
        if ovulated_at is not None:
            days_post_ov = max(0.0, t - ovulated_at)
            # Bell-shaped corpus luteum secretion peaking ~6-7 days post-ovulation, then luteolysis
            cl_secretion = 0.4 + 16.5 * math.exp(-((days_post_ov - 6.5) ** 2) / 22.0)
        else:
            cl_secretion = 0.4
        d_p4 = 0.42 * (cl_secretion - p4)

        # 7. Ovarian Theca Androgen (T) Dynamics (continuous insulin co-gonadotropin effect)
        theca_gain = 0.85 + 0.95 * sigma_ins
        androg_stim = theca_gain * lh * (1.0 + 0.018 * max(0.0, insulin_level - 10.0))
        d_androg = 0.30 * (androg_stim - 0.44 * t_androg)

        return np.array([d_gnrh, d_lh, d_fsh, d_e2, d_p4, d_androg, d_foll], dtype=float)

    def simulate_30_days(
        self,
        fasting_glucose: float = 95.0,
        fasting_insulin: float = 10.0,
        resting_hr: float = 72.0,
        stress_score: float = 25.0,
        bmi: float = 23.0,
        in_remission_treatment: bool = False,
        is_healthy: Optional[bool] = None,  # Deprecated & ignored — continuous physics only
        initial_lh: Optional[float] = None,
        initial_fsh: Optional[float] = None,
        initial_testosterone: Optional[float] = None,
    ) -> HormonalSimulationResult:
        """Simulate 30-day continuous HPO-axis kinetics using 4th-order Runge-Kutta (RK4)."""
        del is_healthy  # Strictly ignored: zero discrete label switches allowed
        start_t = time.perf_counter()

        # Smooth continuous metabolic & neuroendocrine parameters
        eff_insulin = max(4.0, float(fasting_insulin) * (0.65 if in_remission_treatment else 1.0))
        eff_stress = max(5.0, float(stress_score) * (0.55 if in_remission_treatment else 1.0))
        eff_glu = float(fasting_glucose)
        eff_bmi = float(bmi)
        eff_rhr = float(resting_hr)

        # Mild continuous sympathetic stress adjustment from elevated resting HR / glucose
        eff_stress = eff_stress + max(0.0, (eff_rhr - 76.0) * 0.4)
        eff_insulin_met = eff_insulin + max(0.0, (eff_glu - 105.0) * 0.08)

        # Smooth aromatase efficiency (continuous function of insulin and adiposity)
        sigma_ins0 = _sigmoid(0.28 * (eff_insulin_met - 13.0))
        sigma_bmi0 = _sigmoid(0.35 * (eff_bmi - 27.5))
        aromatase = max(0.55, min(1.15, 1.12 - 0.38 * sigma_ins0 - 0.12 * sigma_bmi0))

        # Continuous initial state derived smoothly from entered labs or neutral physiological baselines
        init_lh = float(initial_lh) if initial_lh is not None else (5.0 + 7.5 * sigma_ins0)
        init_fsh = float(initial_fsh) if initial_fsh is not None else 5.5
        init_t = float(initial_testosterone) if initial_testosterone is not None else (25.0 + 38.0 * sigma_ins0)
        init_gnrh = 9.5 + 5.5 * sigma_ins0 + 3.0 * _sigmoid(0.10 * (init_t - 48.0))
        initial_state = np.array([init_gnrh, init_lh, init_fsh, 45.0, 0.4, init_t, 4.8], dtype=float)

        t_steps = np.arange(0.0, 30.0 + self.dt, self.dt)
        n_steps = len(t_steps)
        traj = np.zeros((n_steps, 7), dtype=float)
        traj[0] = initial_state

        ovulation_day: Optional[float] = None
        follicle_arrest = False

        for i in range(n_steps - 1):
            t = float(t_steps[i])
            y = traj[i]

            k1 = self._ode_derivatives(t, y, eff_insulin_met, eff_stress, aromatase, ovulated_at=ovulation_day)
            k2 = self._ode_derivatives(t + 0.5 * self.dt, y + 0.5 * self.dt * k1, eff_insulin_met, eff_stress, aromatase, ovulated_at=ovulation_day)
            k3 = self._ode_derivatives(t + 0.5 * self.dt, y + 0.5 * self.dt * k2, eff_insulin_met, eff_stress, aromatase, ovulated_at=ovulation_day)
            k4 = self._ode_derivatives(t + self.dt, y + self.dt * k3, eff_insulin_met, eff_stress, aromatase, ovulated_at=ovulation_day)

            y_next = y + (self.dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            y_next = np.maximum(y_next, [6.0, 1.0, 1.0, 15.0, 0.1, 12.0, 2.0])
            traj[i + 1] = y_next

            # Continuous mechanistic ovulation gate: dominant follicle >= 17.5 mm + pre-ovulatory LH surge >= 14 mIU/mL
            if ovulation_day is None and t >= 9.0 and y_next[6] >= 17.5 and y_next[1] >= 14.0:
                ovulation_day = round(float(t + self.dt), 1)

            if ovulation_day is None and t >= 18.0 and y_next[6] <= 9.5:
                follicle_arrest = True

        daily_indices = [int(i * (1.0 / self.dt)) for i in range(31) if int(i * (1.0 / self.dt)) < n_steps]

        days_out = [float(t_steps[idx]) for idx in daily_indices]
        gnrh_out = [float(traj[idx, 0]) for idx in daily_indices]
        lh_out = [float(traj[idx, 1]) for idx in daily_indices]
        fsh_out = [float(traj[idx, 2]) for idx in daily_indices]
        e2_out = [float(traj[idx, 3]) for idx in daily_indices]
        p4_out = [float(traj[idx, 4]) for idx in daily_indices]
        androg_out = [float(traj[idx, 5]) for idx in daily_indices]
        foll_out = [float(traj[idx, 6]) for idx in daily_indices]

        mean_lh_fsh = float(np.mean(traj[:, 1]) / max(1.0, np.mean(traj[:, 2])))
        theca_index = min(100.0, max(5.0, (mean_lh_fsh / 2.5) * 55.0 + (eff_insulin_met / 25.0) * 45.0))

        if ovulation_day is not None:
            expl = (
                f"[Educational Mechanistic Simulation] Continuous HPO-axis RK4 model reached ovulatory "
                f"threshold at Day {ovulation_day:.1f} (peak follicle {max(foll_out):.1f} mm, peak P4 "
                f"{max(p4_out):.1f} ng/mL, mean LH:FSH {mean_lh_fsh:.2f}). Not a clinical ovulation test."
            )
        else:
            expl = (
                f"[Educational Mechanistic Simulation] Continuous HPO-axis RK4 model exhibited follicular "
                f"arrest (peak follicle {max(foll_out):.1f} mm) under elevated LH:FSH ({mean_lh_fsh:.2f}) "
                f"and simulated thecal androgen load ({max(androg_out):.0f} ng/dL). Not a clinical diagnosis."
            )

        return HormonalSimulationResult(
            days=days_out,
            gnrh_pulse_rate=gnrh_out,
            lh_concentration=lh_out,
            fsh_concentration=fsh_out,
            estradiol_concentration=e2_out,
            progesterone_concentration=p4_out,
            androgen_concentration=androg_out,
            dominant_follicle_diameter_mm=foll_out,
            ovulation_occurred=bool(ovulation_day is not None),
            ovulation_day=ovulation_day,
            follicular_arrest_detected=follicle_arrest,
            mean_lh_fsh_ratio=mean_lh_fsh,
            theca_hyperplasia_index=theca_index,
            mechanistic_explanation=expl,
            calculation_time_ms=(time.perf_counter() - start_t) * 1000.0,
        )

    def simulate_cycle(
        self,
        profile: Optional[Dict[str, Any]] = None,
        intervention: Optional[str] = None,
    ) -> HormonalSimulationResult:
        """Run continuous HPO-axis mechanistic simulation from entered continuous profile parameters."""
        prof = profile or {}
        glu = float(prof.get("fasting_glucose") or prof.get("glucose_mg_dl") or prof.get("glucose") or 95.0)
        ins = float(prof.get("fasting_insulin_uIU_ml") or prof.get("fasting_insulin") or prof.get("insulin") or 10.0)
        rhr = float(prof.get("resting_hr_bpm") or prof.get("pulse") or 72.0)
        bmi = float(prof.get("bmi") or 23.5)
        stress = float(prof.get("stress_score") or 25.0)

        init_lh_raw = prof.get("lh_miu_ml", prof.get("lh_mIU_ml", prof.get("lh")))
        init_fsh_raw = prof.get("fsh_miu_ml", prof.get("fsh_mIU_ml", prof.get("fsh")))
        init_t_raw = prof.get(
            "total_testosterone_ng_dl",
            prof.get("serum_testosterone_ng_dl", prof.get("total_testosterone", prof.get("testosterone"))),
        )
        init_lh = float(init_lh_raw) if init_lh_raw is not None else None
        init_fsh = float(init_fsh_raw) if init_fsh_raw is not None else None
        init_t = float(init_t_raw) if init_t_raw is not None else None

        in_rem = False
        if intervention in ("lifestyle", "metformin_inositol", "letrozole", "progesterone"):
            in_rem = True
            if intervention == "metformin_inositol":
                ins *= 0.55
                glu *= 0.90
            elif intervention == "letrozole":
                ins *= 0.85
            elif intervention == "lifestyle":
                stress *= 0.60
                rhr *= 0.94

        return self.simulate_30_days(
            fasting_glucose=glu,
            fasting_insulin=ins,
            resting_hr=rhr,
            stress_score=stress,
            bmi=bmi,
            in_remission_treatment=in_rem,
            initial_lh=init_lh,
            initial_fsh=init_fsh,
            initial_testosterone=init_t,
        )


# Backwards-compatible alias for legacy imports
HormonalNeuralODE = MechanisticHPOAxisODESimulator
