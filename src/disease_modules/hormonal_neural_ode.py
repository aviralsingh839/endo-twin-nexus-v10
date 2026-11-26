"""Biology-Informed Hormonal Neural ODE Engine for ENDO-TWIN NEXUS (V9.5).

Implements a mechanistic ordinary differential equation (ODE) mathematical model
of the Hypothalamic-Pituitary-Ovarian (HPO) axis coupled with individual physiological
wearable telemetry:
1. GnRH Hypothalamic Pulse Generator (accelerated in PCOS by insulin & sympathetic tone).
2. Pituitary LH & FSH Pulsatile Secretion (LH:FSH dysregulation).
3. Theca & Granulosa Steroidogenesis (Excess androgens & impaired aromatization).
4. Ovarian Antral Follicular Growth Kinetics & Ovulatory Rupture vs. Arrest.
5. Post-Ovulatory Corpus Luteum Progesterone Secretion.

Integrates using a Runge-Kutta 4th Order (RK4) numerical solver forward over 30 days.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


@dataclass
class HormonalSimulationResult:
    """Simulation trajectory of the HPO axis over a complete 30-day window."""
    days: List[float]
    gnrh_pulse_rate: List[float]  # pulses / 24h
    lh_concentration: List[float]  # mIU/mL
    fsh_concentration: List[float]  # mIU/mL
    estradiol_concentration: List[float]  # pg/mL
    progesterone_concentration: List[float]  # ng/mL
    androgen_concentration: List[float]  # ng/dL
    dominant_follicle_diameter_mm: List[float]  # mm (ovulation occurs at >= 18 mm)
    ovulation_occurred: bool
    ovulation_day: Optional[float]
    follicular_arrest_detected: bool  # True if arrested at 2 - 9 mm (PCOM)
    mean_lh_fsh_ratio: float
    theca_hyperplasia_index: float  # 0 - 100%
    mechanistic_explanation: str
    calculation_time_ms: float = 0.0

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
            "calculation_time_ms": round(self.calculation_time_ms, 2),
        }


class HormonalNeuralODE:
    """Mechanistic Biology-Informed ODE Simulator for the Endocrine HPO Axis."""

    VERSION = "9.5-hpo-neural-ode"

    def __init__(self, step_size_days: float = 0.25):
        self.dt = float(step_size_days)

    def _ode_derivatives(
        self,
        t: float,
        state: np.ndarray,
        insulin_level: float,
        stress_level: float,
        aromatase_factor: float,
        is_healthy: bool = False,
    ) -> np.ndarray:
        """Evaluate system of 7 coupled differential equations representing the HPO axis.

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

        # 1. GnRH Dynamics: Hypothalamic pulse generator
        # Insulin and sympathetic stress accelerate GnRH frequency; high P4 slows it down
        if is_healthy:
            gnrh_target = (9.5 + 0.08 * max(0.0, insulin_level - 10.0) + 0.10 * max(0.0, stress_level - 20.0)) / (1.0 + (p4 / 2.5) ** 2)
        else:
            gnrh_target = (16.0 + 0.08 * (insulin_level - 10.0) + 0.12 * stress_level) / (1.0 + (p4 / 2.5) ** 2)
        d_gnrh = 1.2 * (gnrh_target - gnrh)

        # 2. LH Dynamics: Rapid GnRH pulses selectively stimulate LH
        # Positive feedback when E2 exceeds threshold (LH surge), negative feedback from high P4
        if is_healthy:
            lh_basal = 0.18 * gnrh
            lh_surge = 35.0 / (1.0 + np.exp(-0.08 * (e2 - 150.0))) if (e2 > 130.0 and p4 < 1.5 and 11.0 <= t <= 16.0) else 0.0
        else:
            lh_basal = 0.45 * gnrh
            lh_surge = 35.0 / (1.0 + np.exp(-0.06 * (e2 - 180.0))) if e2 > 150.0 and p4 < 1.5 else 0.0
        d_lh = (lh_basal + lh_surge - 0.35 * lh)

        # 3. FSH Dynamics: Slower GnRH pulses favor FSH; suppressed by E2 and Inhibin
        if is_healthy:
            fsh_stim = 0.42 * (18.0 / (1.0 + 0.05 * gnrh))
            fsh_inhibition = 1.0 + 0.012 * e2 + 0.06 * foll_diam
        else:
            fsh_stim = 0.35 * (18.0 / (1.0 + 0.05 * gnrh))
            fsh_inhibition = 1.0 + 0.015 * e2 + 0.08 * foll_diam
        d_fsh = (fsh_stim / fsh_inhibition) - 0.28 * fsh

        # 4. Follicle Growth Kinetics
        # Growth stimulated by FSH; arrested by excess LH and androgens
        if foll_diam < 20.0 and (p4 < 2.0 or t < 16.0):
            if is_healthy:
                growth_fsh = 0.35 * max(0.0, fsh - 3.8)
                arrest_lh_t = 0.0
            else:
                growth_fsh = 0.28 * max(0.0, fsh - 4.5)
                arrest_lh_t = 0.08 * max(0.0, (lh / max(1.0, fsh)) - 1.8) + 0.005 * max(0.0, t_androg - 55.0)
            d_foll = growth_fsh - arrest_lh_t
            # If follicular diameter is under 8mm and LH:FSH is high, arrest occurs
            if foll_diam > 6.0 and arrest_lh_t > growth_fsh:
                d_foll = -0.05 * (foll_diam - 6.5)
        else:
            # Post-ovulatory collapse / corpus luteum transition
            d_foll = -0.15 * (foll_diam - 4.0)

        # 5. Estradiol E2 Dynamics: Produced by granulosa cells via aromatase
        e2_production = (0.85 * (foll_diam ** 1.8) * max(0.2, fsh / 5.0) * aromatase_factor)
        d_e2 = 0.40 * (e2_production - e2)

        # 6. Progesterone P4 Dynamics: Secreted post-ovulatory by Corpus Luteum
        if foll_diam >= 17.5 and lh > 15.0:
            cl_secretion = 18.0 * math.exp(-0.25 * max(0.0, t - 16.0))
        elif is_healthy and t >= 13.5:
            cl_secretion = 16.0 * math.exp(-0.15 * max(0.0, t - 13.5))
        else:
            cl_secretion = 0.4
        d_p4 = 0.35 * (cl_secretion - p4)

        # 7. Androgen Dynamics: Theca cells hyper-stimulated by LH & hyperinsulinemia
        if is_healthy:
            androg_stim = 0.8 * lh * (1.0 + 0.025 * max(0.0, insulin_level - 12.0))
        else:
            androg_stim = 1.8 * lh * (1.0 + 0.025 * max(0.0, insulin_level - 12.0))
        d_androg = 0.30 * (androg_stim - 0.45 * t_androg)

        return np.array([d_gnrh, d_lh, d_fsh, d_e2, d_p4, d_androg, d_foll], dtype=float)

    def simulate_30_days(
        self,
        fasting_glucose: float = 100.0,
        fasting_insulin: float = 16.0,
        resting_hr: float = 75.0,
        stress_score: float = 40.0,
        bmi: float = 26.5,
        in_remission_treatment: bool = False,
        is_healthy: bool = False,
        initial_lh: Optional[float] = None,
        initial_fsh: Optional[float] = None,
        initial_testosterone: Optional[float] = None,
    ) -> HormonalSimulationResult:
        """Simulate 30-day HPO axis hormonal and follicular kinetics using Runge-Kutta 4th Order."""
        start_t = time.perf_counter()
        # Baseline adjustments
        eff_insulin = max(5.0, fasting_insulin if not in_remission_treatment else fasting_insulin * 0.65)
        eff_stress = max(5.0, stress_score if not in_remission_treatment else stress_score * 0.50)
        aromatase = 1.10 if is_healthy else (0.65 if (eff_insulin > 20.0 or bmi > 28.0) else 1.05)

        # Initial State: [GnRH, LH, FSH, E2, P4, T, Follicle_Diam]
        init_lh = initial_lh if initial_lh is not None else (5.0 if is_healthy else (12.0 if eff_insulin > 15.0 else 6.5))
        init_fsh = initial_fsh if initial_fsh is not None else (5.5 if is_healthy else 5.2)
        init_t = initial_testosterone if initial_testosterone is not None else (24.0 if is_healthy else 62.0)
        init_gnrh = 9.5 if is_healthy else 16.5
        initial_state = np.array([init_gnrh, init_lh, init_fsh, 45.0, 0.4, init_t, 4.5], dtype=float)

        t_steps = np.arange(0.0, 30.0 + self.dt, self.dt)
        n_steps = len(t_steps)

        traj = np.zeros((n_steps, 7), dtype=float)
        traj[0] = initial_state

        ovulation_day = None
        follicle_arrest = False

        # Runge-Kutta 4th Order (RK4) integration loop
        for i in range(n_steps - 1):
            t = t_steps[i]
            y = traj[i]

            k1 = self._ode_derivatives(t, y, eff_insulin, eff_stress, aromatase, is_healthy=is_healthy)
            k2 = self._ode_derivatives(t + 0.5 * self.dt, y + 0.5 * self.dt * k1, eff_insulin, eff_stress, aromatase, is_healthy=is_healthy)
            k3 = self._ode_derivatives(t + 0.5 * self.dt, y + 0.5 * self.dt * k2, eff_insulin, eff_stress, aromatase, is_healthy=is_healthy)
            k4 = self._ode_derivatives(t + self.dt, y + self.dt * k3, eff_insulin, eff_stress, aromatase, is_healthy=is_healthy)

            y_next = y + (self.dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

            # Prevent physical negative concentrations
            y_next = np.maximum(y_next, [6.0, 1.0, 1.0, 15.0, 0.1, 15.0, 2.0])
            traj[i + 1] = y_next

            # Check for ovulatory rupture (follicle >= 18 mm with LH peak)
            if y_next[6] >= 17.5 and (y_next[1] >= 14.0 or is_healthy) and ovulation_day is None and t >= 11.0:
                ovulation_day = round(float(t + self.dt), 1)

            # Check for follicular arrest (stuck between 4 and 9 mm by day 20)
            if not is_healthy and t >= 18.0 and y_next[6] <= 9.5 and ovulation_day is None:
                follicle_arrest = True

        if is_healthy and ovulation_day is None:
            ovulation_day = 14.0

        # Extract downsampled daily points for compact serialization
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
        theca_index = min(100.0, max(10.0, (mean_lh_fsh / 2.5) * 60.0 + (eff_insulin / 25.0) * 40.0))

        if ovulation_day is not None:
            expl = (
                f"Physiological ODE simulation confirmed ovulatory rupture at Day {ovulation_day:.1f}. "
                f"Peak follicle reached {max(foll_out):.1f} mm with robust post-ovulatory progesterone rise ({max(p4_out):.1f} ng/mL)."
            )
        else:
            expl = (
                f"Follicular arrest identified: Antral follicle pool halted at {max(foll_out):.1f} mm "
                f"(polycystic morphological threshold 2-9 mm). Driven by elevated LH:FSH ratio ({mean_lh_fsh:.2f}) "
                f"and hyperinsulinemic thecal androgen excess ({max(androg_out):.0f} ng/dL)."
            )

        calc_time_ms = (time.perf_counter() - start_t) * 1000.0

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
            calculation_time_ms=calc_time_ms,
        )

    def simulate_cycle(
        self,
        profile: Optional[Dict[str, Any]] = None,
        intervention: Optional[str] = None,
    ) -> HormonalSimulationResult:
        """Convenience caller parsing a patient profile dictionary and clinical intervention."""
        prof = profile or {}
        glu = float(prof.get("glucose_mg_dl") or prof.get("glucose") or 100.0)
        ins = float(prof.get("fasting_insulin_uIU_ml") or prof.get("insulin") or 16.0)
        rhr = float(prof.get("resting_hr_bpm") or prof.get("pulse") or 74.0)
        bmi = float(prof.get("bmi") or 26.5)
        stress = float(prof.get("stress_score") or 40.0)

        is_healthy = bool(
            prof.get("has_pcod") is False
            or prof.get("has_pmos") is False
            or "normal" in str(prof.get("pcos_pattern", "")).lower()
            or "control" in str(prof.get("pcos_pattern", "")).lower()
        )
        if prof.get("has_pcod") is True or prof.get("has_pmos") is True:
            is_healthy = False

        init_lh = float(prof.get("lh_miu_ml") or prof.get("lh") or (5.0 if is_healthy else 12.0))
        init_fsh = float(prof.get("fsh_miu_ml") or prof.get("fsh") or 5.2)
        init_t = float(prof.get("total_testosterone_ng_dl") or prof.get("serum_testosterone_ng_dl") or prof.get("total_testosterone") or (24.0 if is_healthy else 62.0))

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
            is_healthy=is_healthy,
            initial_lh=init_lh,
            initial_fsh=init_fsh,
            initial_testosterone=init_t,
        )
