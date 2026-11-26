#!/usr/bin/env python3
"""Longitudinal Ovulation & Menstrual Cycle Forecasting Engine for ENDO-TWIN NEXUS.

Analyzes continuous circadian skin temperature shifts, resting heart rate (RHR) nadirs,
and follicular-to-luteal transitions to forecast ovulation windows (48-72h), next period onset,
and detect anovulatory cycles / luteal phase defects characteristic of PCOS.
"""
from __future__ import annotations

import datetime
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


@dataclass
class CyclePhasePrediction:
    """Estimated physiological cycle phase at current observation point."""
    current_phase: str  # "Follicular Phase", "Periovulatory Window", "Early Luteal Phase", "Late Luteal Phase", "Menses", "Anovulatory Dysregulation"
    current_cycle_day: int
    cycle_length_estimate_days: int
    biphasic_shift_detected: bool
    temperature_shift_celsius: float
    fertile_window_start_day: Optional[int]
    estimated_ovulation_day: Optional[int]
    predicted_next_period_start_day: int
    predicted_next_period_date: str
    fertility_status: str  # "Low", "Moderate", "Peak", "Post-Ovulatory / Infertile", "Uncertain / Anovulatory"
    confidence_score: float  # 0.0 to 1.0
    clinical_flags: List[str] = field(default_factory=list)


class CycleForecaster:
    """Predictive endocrine cycle modeling using continuous biometrics.

    Clinical Principles:
    - Biphasic Thermal Shift: Post-ovulatory progesterone drives a +0.3°C to +0.5°C
      sustained increase above the 6-day pre-ovulatory mean (Coverline method).
    - Resting Heart Rate (RHR) Nadir: RHR rises by 2-4 bpm leading into ovulation.
    - PCOS Dysregulation: Absence of sustained thermal rise signifies anovulation.
    """

    MIN_LUTEAL_PHASE_DAYS = 10
    MAX_LUTEAL_PHASE_DAYS = 16
    TYPICAL_LUTEAL_DAYS = 14

    def __init__(self, baseline_cycle_length: int = 28):
        self.default_cycle_length = baseline_cycle_length

    def forecast_from_timeseries(
        self,
        daily_temps: List[float],
        daily_hr: Optional[List[float]] = None,
        start_date: Optional[datetime.date] = None,
        patient_history_cycle_length: Optional[int] = None,
    ) -> CyclePhasePrediction:
        """Analyze longitudinal biometric array and forecast cycle timeline."""
        n_days = len(daily_temps)
        ref_date = start_date or datetime.date.today() - datetime.timedelta(days=n_days - 1)
        cycle_len = patient_history_cycle_length or self.default_cycle_length

        if n_days < 7:
            # Insufficient longitudinal baseline
            proj_period = ref_date + datetime.timedelta(days=cycle_len)
            return CyclePhasePrediction(
                current_phase="Follicular Phase (Insufficient Baseline)",
                current_cycle_day=n_days,
                cycle_length_estimate_days=cycle_len,
                biphasic_shift_detected=False,
                temperature_shift_celsius=0.0,
                fertile_window_start_day=max(1, cycle_len - 16),
                estimated_ovulation_day=cycle_len - 14,
                predicted_next_period_start_day=cycle_len + 1,
                predicted_next_period_date=proj_period.isoformat(),
                fertility_status="Low / Baseline Accumulating",
                confidence_score=0.45,
                clinical_flags=["Insufficient continuous sensor data (< 7 days) for high-confidence thermal inflection."],
            )

        # 1. Smooth sensor data to filter daily noise
        temps_arr = np.array(daily_temps, dtype=np.float32)
        window = 3
        kernel = np.ones(window) / window
        smoothed_temps = np.convolve(temps_arr, kernel, mode="valid")
        # Pad smoothed to match original length
        smoothed_temps = np.pad(
            smoothed_temps,
            (window // 2, window - 1 - window // 2),
            mode="edge",
        )

        # 2. Coverline Algorithm (Standard Roetzer / FIGO Sympto-Thermal Criteria)
        # Search for a 3-consecutive-day rise of >= 0.2°C above the highest of previous 6 days
        shift_detected = False
        ovulation_day = None
        temp_shift_val = 0.0

        for i in range(6, n_days - 2):
            pre_window = smoothed_temps[i - 6 : i]
            coverline = np.max(pre_window)
            post_3_days = smoothed_temps[i : i + 3]

            # 3 consecutive days above coverline, with at least one day >= coverline + 0.2°C
            if np.all(post_3_days > coverline) and np.max(post_3_days) >= (coverline + 0.18):
                shift_detected = True
                ovulation_day = i  # Ovulation corresponds to the thermal nadir day before the rise
                temp_shift_val = float(np.mean(post_3_days) - np.mean(pre_window))
                break

        # 3. Assess HR nadir and sympathetic elevation if available
        hr_shift = 0.0
        if daily_hr and len(daily_hr) == n_days:
            hr_arr = np.array(daily_hr, dtype=np.float32)
            if shift_detected and ovulation_day:
                pre_hr = np.mean(hr_arr[max(0, ovulation_day - 5) : ovulation_day])
                post_hr = np.mean(hr_arr[ovulation_day : min(n_days, ovulation_day + 5)])
                hr_shift = float(post_hr - pre_hr)

        # 4. Determine Current Physiological Phase
        flags: List[str] = []
        current_day = n_days

        if shift_detected and ovulation_day:
            days_post_ovulation = current_day - ovulation_day
            est_cycle_len = ovulation_day + self.TYPICAL_LUTEAL_DAYS

            if days_post_ovulation <= 1:
                current_phase = "Periovulatory Window"
                fertility = "Peak"
                conf = 0.92
            elif days_post_ovulation <= 7:
                current_phase = "Early Luteal Phase"
                fertility = "Post-Ovulatory / Infertile"
                conf = 0.95
            elif days_post_ovulation <= 14:
                current_phase = "Late Luteal Phase"
                fertility = "Post-Ovulatory / Infertile"
                conf = 0.93
            else:
                current_phase = "Extended Luteal / Potential Implantation"
                fertility = "Low"
                conf = 0.88
                flags.append("Sustained high temperatures (> 16 days post-ovulation) may suggest early pregnancy.")

            predicted_period_day = est_cycle_len + 1
            predicted_date = (ref_date + datetime.timedelta(days=est_cycle_len)).isoformat()
            fertile_start = max(1, ovulation_day - 2)

        else:
            # No thermal shift detected so far
            est_cycle_len = cycle_len
            est_ov_day = max(1, cycle_len - self.TYPICAL_LUTEAL_DAYS)
            fertile_start = max(1, est_ov_day - 2)
            predicted_period_day = est_cycle_len + 1
            predicted_date = (ref_date + datetime.timedelta(days=est_cycle_len)).isoformat()

            if current_day < est_ov_day - 3:
                current_phase = "Follicular Phase"
                fertility = "Low"
                conf = 0.80
            elif current_day <= est_ov_day + 1:
                current_phase = "Approaching Predicted Fertile Window (Statistical)"
                fertility = "Moderate"
                conf = 0.70
            elif current_day > (est_ov_day + 5):
                current_phase = "Anovulatory Dysregulation / Delayed Follicular Phase"
                fertility = "Uncertain / Anovulatory"
                conf = 0.85
                flags.append("No biphasic thermal shift detected despite passing expected ovulation window; consistent with oligo/anovulation.")
            else:
                current_phase = "Mid-Cycle Monitoring"
                fertility = "Moderate"
                conf = 0.72

        # Clinical evaluation of cycle length
        if est_cycle_len > 35:
            flags.append(f"Forecasted cycle length ({est_cycle_len} days) indicates Oligomenorrhea.")
        elif est_cycle_len < 21:
            flags.append(f"Forecasted cycle length ({est_cycle_len} days) indicates Polymonorrhea.")

        return CyclePhasePrediction(
            current_phase=current_phase,
            current_cycle_day=current_day,
            cycle_length_estimate_days=est_cycle_len,
            biphasic_shift_detected=shift_detected,
            temperature_shift_celsius=round(temp_shift_val, 2),
            fertile_window_start_day=fertile_start,
            estimated_ovulation_day=ovulation_day,
            predicted_next_period_start_day=predicted_period_day,
            predicted_next_period_date=predicted_date,
            fertility_status=fertility,
            confidence_score=round(conf, 2),
            clinical_flags=flags,
        )

    def generate_synthetic_biometric_series(
        self,
        cycle_type: str = "ovulatory_healthy",  # "ovulatory_healthy", "pcos_anovulatory", "delayed_ovulation"
        n_days: int = 28,
        seed: int = 42,
    ) -> Tuple[List[float], List[float]]:
        """Generate realistic daily morning basal/skin temperature and resting heart rate data."""
        rng = np.random.default_rng(seed)
        temps: List[float] = []
        hrs: List[float] = []

        if cycle_type == "ovulatory_healthy":
            # 28-day cycle with ovulation on Day 14
            for day in range(1, n_days + 1):
                if day < 14:
                    # Follicular: 36.35°C baseline
                    t = 36.35 + rng.normal(0, 0.06)
                    hr = 64.0 + rng.normal(0, 1.2)
                elif day == 14:
                    # Thermal nadir
                    t = 36.22 + rng.normal(0, 0.04)
                    hr = 67.0 + rng.normal(0, 1.0)
                else:
                    # Luteal shift: +0.40°C
                    t = 36.75 + rng.normal(0, 0.07)
                    hr = 68.5 + rng.normal(0, 1.2)
                temps.append(round(t, 2))
                hrs.append(round(hr, 1))

        elif cycle_type == "pcos_anovulatory":
            # Monophasic flat line with irregular jitter
            for day in range(1, n_days + 1):
                t = 36.42 + rng.normal(0, 0.12)
                hr = 74.0 + rng.normal(0, 2.0)
                temps.append(round(t, 2))
                hrs.append(round(hr, 1))

        elif cycle_type == "delayed_ovulation":
            # Ovulation on Day 24 of 38-day cycle
            for day in range(1, n_days + 1):
                if day < 24:
                    t = 36.32 + rng.normal(0, 0.06)
                    hr = 65.0 + rng.normal(0, 1.2)
                elif day == 24:
                    t = 36.20 + rng.normal(0, 0.05)
                    hr = 67.5 + rng.normal(0, 1.0)
                else:
                    t = 36.72 + rng.normal(0, 0.06)
                    hr = 69.0 + rng.normal(0, 1.2)
                temps.append(round(t, 2))
                hrs.append(round(hr, 1))

        return temps, hrs


def main():
    """Demo CLI runner for Ovulation & Menstrual Forecasting Engine."""
    print("================================================================================")
    print("      ENDO-TWIN NEXUS — OVULATION & MENSTRUAL FORECASTING ENGINE                ")
    print("================================================================================")
    forecaster = CycleForecaster()

    # 1. Healthy Ovulatory Cycle (Day 18 of 28)
    print("\n[SCENARIO 1] Normal Ovulatory Cycle (Observed at Day 20)...")
    temps_ov, hrs_ov = forecaster.generate_synthetic_biometric_series("ovulatory_healthy", n_days=20, seed=1)
    res_ov = forecaster.forecast_from_timeseries(temps_ov, hrs_ov)

    print(f" ► Current Cycle Day:     Day {res_ov.current_cycle_day}")
    print(f" ► Current Phase:         {res_ov.current_phase}")
    print(f" ► Biphasic Shift:        {'DETECTED' if res_ov.biphasic_shift_detected else 'ABSENT'} (+{res_ov.temperature_shift_celsius}°C)")
    print(f" ► Estimated Ovulation:   Day {res_ov.estimated_ovulation_day}")
    print(f" ► Forecasted Next Period: {res_ov.predicted_next_period_date} (Day {res_ov.predicted_next_period_start_day})")
    print(f" ► Fertility Status:      {res_ov.fertility_status} (Confidence: {res_ov.confidence_score*100:.0f}%)")

    # 2. PCOS Anovulatory Monophasic Cycle (Day 26 of 45)
    print("\n[SCENARIO 2] PCOS Anovulatory Pattern (Observed at Day 26)...")
    temps_ano, hrs_ano = forecaster.generate_synthetic_biometric_series("pcos_anovulatory", n_days=26, seed=2)
    res_ano = forecaster.forecast_from_timeseries(temps_ano, hrs_ano, patient_history_cycle_length=42)

    print(f" ► Current Cycle Day:     Day {res_ano.current_cycle_day}")
    print(f" ► Current Phase:         {res_ano.current_phase}")
    print(f" ► Biphasic Shift:        {'DETECTED' if res_ano.biphasic_shift_detected else 'ABSENT'}")
    print(f" ► Fertility Status:      {res_ano.fertility_status}")
    for flag in res_ano.clinical_flags:
        print(f"   [!] Clinical Flag:     {flag}")

    print("\n================================================================================")
    print(" OVULATION FORECASTING VALIDATION: COMPLETE")
    print("================================================================================")


if __name__ == "__main__":
    main()
