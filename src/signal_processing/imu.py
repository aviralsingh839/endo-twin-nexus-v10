"""IMU motion/activity feature extraction."""
from __future__ import annotations

from collections import deque
from typing import Deque

import numpy as np

from src.signal_processing.filters import rolling_rms
from src.utils.math_utils import clamp


class IMUProcessor:
    def __init__(self, history_s: float = 180.0, fs_hz: float = 50.0):
        self.maxlen = int(history_s * fs_hz)
        self.times: Deque[float] = deque(maxlen=self.maxlen)
        self.vm: Deque[float] = deque(maxlen=self.maxlen)
        self.gyro_vm: Deque[float] = deque(maxlen=self.maxlen)
        # Real-time pedometer state
        self.step_count: int = 0
        self.last_step_ts: float = 0.0
        self.step_times: Deque[float] = deque(maxlen=60)
        self._filt_dyn: float = 0.0
        self._prev_dyn: float = 0.0
        self._prev_slope: float = 0.0
        self.tilt_deg: Deque[float] = deque(maxlen=self.maxlen)

    def add_sample(self, timestamp_s: float, ax_g: float, ay_g: float, az_g: float, gx: float, gy: float, gz: float) -> None:
        vm = float(np.sqrt(ax_g * ax_g + ay_g * ay_g + az_g * az_g))
        gyro_vm = float(np.sqrt(gx * gx + gy * gy + gz * gz))
        ts = float(timestamp_s)
        self.times.append(ts)
        self.vm.append(vm)
        self.gyro_vm.append(gyro_vm)

        # Gravitational tilt angle calculation from accelerometer orientation
        if vm > 0.1:
            tilt = float(np.arccos(np.clip(az_g / vm, -1.0, 1.0)) * (180.0 / np.pi))
            self.tilt_deg.append(tilt)

        # Real step detector: isolate dynamic acceleration
        dyn = abs(vm - 1.0)
        self._filt_dyn = 0.75 * self._filt_dyn + 0.25 * dyn
        slope = self._filt_dyn - self._prev_dyn

        # Peak detection: rising edge followed by falling edge above threshold
        # Minimum inter-step refractory interval = 0.28s (max 214 spm)
        if self._prev_slope > 0.0 and slope <= 0.0 and self._prev_dyn > 0.12:
            if ts - self.last_step_ts >= 0.28:
                self.step_count += 1
                self.last_step_ts = ts
                self.step_times.append(ts)

        self._prev_slope = slope
        self._prev_dyn = self._filt_dyn

    def features(self, window_s: float = 10.0) -> dict[str, float]:
        if not self.times:
            return {
                "motion_index": 0.0,
                "activity_level": 0.0,
                "low_activity_risk": 0.0,
                "step_count": 0,
                "cadence_spm": 0.0,
                "restlessness_score": 0.0,
                "posture_tilt_deg": 0.0,
            }
        t = np.asarray(self.times)
        vm = np.asarray(self.vm)
        gyro = np.asarray(self.gyro_vm)
        mask = t >= (t[-1] - window_s)
        vmw = vm[mask]
        gyw = gyro[mask]
        if vmw.size < 3:
            return {
                "motion_index": 0.0,
                "activity_level": 0.0,
                "low_activity_risk": 50.0,
                "step_count": int(self.step_count),
                "cadence_spm": 0.0,
                "restlessness_score": 0.0,
                "posture_tilt_deg": 0.0,
            }
        acc_dyn = vmw - 1.0
        jerk = np.diff(vmw, prepend=vmw[0])
        jerk_rms = float(rolling_rms(jerk))
        motion_index = rolling_rms(acc_dyn) + 0.3 * jerk_rms + 0.002 * rolling_rms(gyw)
        # Activity level 0-100. 0.02g quiet, 0.4g active movement.
        activity_level = clamp((motion_index - 0.02) / 0.40 * 100.0, 0.0, 100.0)
        low_activity_risk = clamp(100.0 - activity_level, 0.0, 100.0)

        # Restlessness score (0-100%): nocturnal micro-movements, tossing/turning, and dynamic jerk bursts
        restlessness = clamp((jerk_rms * 250.0 + motion_index * 150.0), 0.0, 100.0)

        # Average posture inclination tilt angle (degrees from vertical)
        avg_tilt = float(np.mean(list(self.tilt_deg)[-int(window_s * 20):])) if self.tilt_deg else 0.0

        # Cadence calculation from recent steps
        cadence_spm = 0.0
        now_ts = t[-1]
        recent_steps = [st for st in self.step_times if now_ts - st <= window_s]
        if len(recent_steps) >= 2:
            dt = recent_steps[-1] - recent_steps[0]
            if dt > 0.5:
                cadence_spm = (len(recent_steps) - 1) / dt * 60.0
        elif len(recent_steps) == 1 and activity_level > 25.0:
            cadence_spm = activity_level * 1.1

        return {
            "motion_index": float(motion_index),
            "activity_level": float(activity_level),
            "low_activity_risk": float(low_activity_risk),
            "step_count": int(self.step_count),
            "cadence_spm": float(round(cadence_spm, 1)),
            "restlessness_score": float(round(restlessness, 1)),
            "posture_tilt_deg": float(round(avg_tilt, 1)),
        }
