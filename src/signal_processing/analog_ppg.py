"""Single-channel analog pulse-sensor processing.

Target: 10/20 Hz low-cost analog Pulse Sensor connected to ESP32 ADC.
The module deliberately does not estimate SpO2 because a single analog PPG
channel does not provide the red/IR pair required for conventional pulse
oximetry.
"""
from __future__ import annotations

from collections import deque
from typing import Deque, Tuple

import numpy as np

from src.config import MAX_HR_BPM, MIN_HR_BPM
from src.signal_processing.hrv import hrv_time_domain
from src.utils.math_utils import clamp


class AnalogPPGProcessor:
    def __init__(self, history_s: float = 180.0, fs_hz: float = 20.0):
        self.fs_hz = float(fs_hz)
        self.maxlen = int(history_s * self.fs_hz)
        self.times: Deque[float] = deque(maxlen=self.maxlen)
        self.raw: Deque[float] = deque(maxlen=self.maxlen)
        self.filtered: Deque[float] = deque(maxlen=self.maxlen)
        self.last_peaks: list[float] = []
        self.last_ibi_s: list[float] = []
        self._last_hr: float | None = None
        self._last_hr_ts: float | None = None
        self._glitch_count: int = 0

    def add_sample(self, timestamp_s: float, value: float) -> None:
        x = float(value)
        self.times.append(float(timestamp_s))
        self.raw.append(x)
        n = len(self.raw)
        win = list(self.raw)[max(0, n - int(self.fs_hz * 12)):]
        arr = np.asarray(win, dtype=float)
        # Robust moving-median detrending followed by an exponential smoother.
        if arr.size >= 5:
            med = float(np.median(arr))
            baseline = float(np.median(
                np.asarray(list(self.raw)[max(0, n - int(self.fs_hz * 2)):], dtype=float)
            ))
            y = x - baseline + (0.15 * (x - med))
        else:
            y = x - float(np.mean(arr)) if arr.size else x
        if self.filtered:
            y = 0.35 * y + 0.65 * self.filtered[-1]
        self.filtered.append(float(y))

    def _effective_fs(self, t: np.ndarray) -> float:
        if t.size < 4:
            return float(self.fs_hz)
        dt = np.diff(t)
        dt = dt[(dt > 1e-4) & (dt < 1.0)]
        if dt.size < 3:
            return float(self.fs_hz)
        med_dt = float(np.median(dt))
        if med_dt <= 0.0:
            return float(self.fs_hz)
        return float(max(5.0, min(200.0, 1.0 / med_dt)))

    def _resample_uniform(self, t: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
        fs_eff = self._effective_fs(t)
        if t.size < 6 or (t[-1] - t[0]) <= 0.0:
            return t, y, fs_eff
        dt = np.diff(t)
        pos_dt = dt[dt > 1e-4]
        if pos_dt.size >= 3 and (float(np.std(pos_dt)) / max(float(np.median(pos_dt)), 1e-6)) > 0.02:
            n_u = max(8, int(round((t[-1] - t[0]) * fs_eff)) + 1)
            t_u = np.linspace(float(t[0]), float(t[-1]), n_u)
            y_u = np.interp(t_u, t, y)
            return t_u, y_u, fs_eff
        return t, y, fs_eff

    def waveform(self, last_s: float = 20.0) -> Tuple[np.ndarray, np.ndarray]:
        if not self.times:
            return np.array([]), np.array([])
        t = np.asarray(self.times, dtype=float)
        y = np.asarray(self.filtered, dtype=float)
        mask = t >= t[-1] - last_s
        return t[mask] - t[-1], y[mask]

    def _bandpass(self, y: np.ndarray, fs_hz: float | None = None) -> np.ndarray:
        if y.size < 8:
            return y
        fs = float(fs_hz if fs_hz is not None else self.fs_hz)
        n = y.size
        spec = np.fft.rfft(y - np.mean(y))
        freqs = np.fft.rfftfreq(n, 1.0 / fs)
        f_lo_stop, f_lo_pass = 0.65, 0.85
        f_hi_pass = min(3.25, 0.42 * fs)
        f_hi_stop = min(3.85, 0.48 * fs)
        gain = np.zeros_like(freqs, dtype=float)
        gain[(freqs >= f_lo_pass) & (freqs <= f_hi_pass)] = 1.0
        lo_ramp = (freqs >= f_lo_stop) & (freqs < f_lo_pass)
        if np.any(lo_ramp):
            gain[lo_ramp] = 0.5 * (1.0 - np.cos(np.pi * (freqs[lo_ramp] - f_lo_stop) / (f_lo_pass - f_lo_stop)))
        hi_ramp = (freqs > f_hi_pass) & (freqs <= f_hi_stop)
        if np.any(hi_ramp) and f_hi_stop > f_hi_pass:
            gain[hi_ramp] = 0.5 * (1.0 + np.cos(np.pi * (freqs[hi_ramp] - f_hi_pass) / (f_hi_stop - f_hi_pass)))
        filtered = np.fft.irfft(spec * gain, n)
        return filtered.astype(float)

    def _autocorrelation_hr(self, y: np.ndarray, fs_hz: float | None = None) -> tuple[float | None, float]:
        fs = float(fs_hz if fs_hz is not None else self.fs_hz)
        if y.size < max(16, int(fs * 4)):
            return None, 0.0
        y_bp = self._bandpass(y, fs_hz=fs)
        y_norm = y_bp - np.mean(y_bp)
        sd = float(np.std(y_norm))
        if sd < 1e-8:
            return None, 0.0
        ac = np.correlate(y_norm, y_norm, mode="full")[y_norm.size - 1:]
        if ac[0] <= 0:
            return None, 0.0
        ac = ac / ac[0]
        lo = max(2, int(fs * 60.0 / 180.0))
        hi = min(len(ac) - 2, int(fs * 60.0 / 40.0))
        if hi <= lo + 2:
            return None, 0.0
        seg = ac[lo:hi + 1]
        peak_idxs = [
            i for i in range(1, len(seg) - 1)
            if seg[i] >= seg[i - 1] and seg[i] > seg[i + 1] and seg[i] >= 0.20
        ]
        if not peak_idxs:
            return None, 0.0
        k = max(peak_idxs, key=lambda idx: float(seg[idx]))

        def _interp_lag(idx: int) -> tuple[float, float]:
            a, b, d = float(seg[idx - 1]), float(seg[idx]), float(seg[idx + 1])
            den = a - 2.0 * b + d
            delta = 0.5 * (a - d) / den if abs(den) > 1e-9 else 0.0
            delta = max(-1.0, min(1.0, delta))
            return max(float(lo + idx + delta), 1.0), float(clamp(b, 0.0, 1.0))

        lag, conf = _interp_lag(k)
        for _ in range(2):
            half_lag = 0.5 * lag
            if half_lag < lo + 1:
                break
            half_candidates = [
                idx for idx in peak_idxs
                if abs((lo + idx) - half_lag) <= max(2.0, 0.16 * half_lag)
            ]
            if not half_candidates:
                break
            hk = max(half_candidates, key=lambda idx: float(seg[idx]))
            h_lag, h_conf = _interp_lag(hk)
            cand_hr = 60.0 * fs / lag
            req_ratio = 0.40 if cand_hr < 54.0 else 0.62
            if h_conf >= max(0.24, req_ratio * conf):
                lag, conf = h_lag, h_conf
            else:
                break

        hr = 60.0 * fs / lag
        return (float(hr) if 40.0 <= hr <= 180.0 else None), conf

    def _peaks(self, window_s: float = 12.0) -> tuple[list[float], float, float | None]:
        if len(self.times) < 20:
            return [], 0.0, None
        t = np.asarray(self.times, dtype=float)
        y = np.asarray(self.filtered, dtype=float)
        if (t[-1] - t[0]) < 4.0:
            return [], 0.0, None
        mask = t >= t[-1] - window_s
        t, y = t[mask], y[mask]
        if y.size < 20 or (t[-1] - t[0]) < 3.0:
            return [], 0.0, None

        t_u, y_u, fs_eff = self._resample_uniform(t, y)
        y_bp = self._bandpass(y_u, fs_hz=fs_eff)
        if np.std(y_bp) < 1e-6:
            return [], 0.0, None

        # Light Savitzky-free smoothing to stay NumPy-only.
        kernel = np.ones(3, dtype=float) / 3.0
        ys = np.convolve(y_bp, kernel, mode="same")
        amp = float(np.percentile(ys, 95) - np.percentile(ys, 5))
        mad_sigma = float(np.median(np.abs(ys - np.median(ys)))) * 1.4826
        snr = float(amp / max(mad_sigma * 8.0, 1e-6))

        std = float(np.std(ys))
        scale = min(std, 1.8 * mad_sigma) if mad_sigma > 1e-6 else std
        threshold = max(float(np.median(ys) + 0.30 * scale), float(np.percentile(ys, 60)))
        min_distance = max(2, int(fs_eff * 60.0 / MAX_HR_BPM))
        peaks: list[int] = []
        for i in range(1, len(ys) - 1):
            if ys[i] >= ys[i - 1] and ys[i] > ys[i + 1] and ys[i] > threshold:
                if not peaks or i - peaks[-1] >= min_distance:
                    peaks.append(i)
                elif ys[i] > ys[peaks[-1]]:
                    peaks[-1] = i

        peak_times = [float(t_u[i]) for i in peaks]
        if len(peak_times) < 2:
            return peak_times, clamp(snr / 8.0, 0.0, 1.0), None

        ibi = np.diff(peak_times)
        ibi = ibi[(ibi >= 60.0 / MAX_HR_BPM) & (ibi <= 60.0 / MIN_HR_BPM)]
        if ibi.size < 2:
            return peak_times, clamp(snr / 8.0, 0.0, 1.0), None

        med = float(np.median(ibi))
        clean = ibi[np.abs(ibi - med) <= 0.25 * med]
        if clean.size < 2:
            clean = ibi

        regularity = float(np.mean(np.abs(clean - np.median(clean)) <= 0.12 * np.median(clean)))
        q = clamp(0.45 * min(1.0, snr / 8.0) + 0.55 * regularity, 0.0, 1.0)
        return peak_times, float(q), float(60.0 / np.median(clean))

    def _stabilize_hr(self, hr: float | None, now_ts: float) -> float | None:
        if hr is None:
            if self._last_hr_ts is not None and (now_ts - self._last_hr_ts) > 5.0:
                self._last_hr = None
                self._glitch_count = 0
            return None
        if self._last_hr is None or self._last_hr_ts is None or (now_ts - self._last_hr_ts) > 6.0:
            self._last_hr = float(hr)
            self._last_hr_ts = float(now_ts)
            self._glitch_count = 0
            return float(round(self._last_hr, 1))

        dt = max(0.1, float(now_ts - self._last_hr_ts))
        diff = float(hr) - self._last_hr
        is_harmonic_glitch = (
            abs(hr - 0.5 * self._last_hr) <= 12.0
            or abs(hr - 2.0 * self._last_hr) <= 16.0
            or abs(diff) > 25.0
        )
        if is_harmonic_glitch:
            self._glitch_count += 1
            if self._glitch_count < 3:
                return float(round(self._last_hr, 1))
            self._glitch_count = 0
            self._last_hr = 0.5 * self._last_hr + 0.5 * float(hr)
            self._last_hr_ts = float(now_ts)
            return float(round(self._last_hr, 1))

        self._glitch_count = 0
        max_step = max(4.0, 12.0 * dt)
        clamped = self._last_hr + max(-max_step, min(max_step, diff))
        self._last_hr = 0.55 * self._last_hr + 0.45 * clamped
        self._last_hr_ts = float(now_ts)
        return float(round(self._last_hr, 1))

    def features(self, motion_index: float = 0.0, personal_baseline_hr: float | None = None) -> dict[str, float | None]:
        peaks, pulse_quality, peak_hr = self._peaks(window_s=12.0)
        self.last_peaks = peaks

        t = np.asarray(self.times, dtype=float)
        y = np.asarray(self.filtered, dtype=float)
        now_ts = float(t[-1]) if t.size else 0.0
        fs_eff = self._effective_fs(t[-200:]) if t.size >= 4 else float(self.fs_hz)

        mask = t >= t[-1] - 12.0 if t.size else np.array([], dtype=bool)
        if mask.size and np.count_nonzero(mask) >= 20:
            _, y_u, w_fs = self._resample_uniform(t[mask], y[mask])
            ac_hr, ac_strength = self._autocorrelation_hr(y_u, fs_hz=w_fs)
        else:
            ac_hr, ac_strength = None, 0.0

        hr: float | None = peak_hr
        if peak_hr is not None and ac_hr is not None and ac_strength >= 0.35:
            if abs(float(peak_hr) - float(ac_hr)) <= 10.0:
                hr = float((2.0 * float(peak_hr) + float(ac_hr)) / 3.0)
                pulse_quality = float(clamp(pulse_quality + 0.12 * ac_strength, 0.0, 1.0))
            elif abs(float(ac_hr) - 2.0 * float(peak_hr)) <= 15.0 and float(ac_hr) <= 165.0:
                hr = float(ac_hr)
            elif abs(float(peak_hr) - 2.0 * float(ac_hr)) <= 15.0:
                if float(peak_hr) > 125.0 and 50.0 <= float(ac_hr) <= 105.0 and ac_strength >= 0.55:
                    hr = float(ac_hr)
                else:
                    hr = float(peak_hr)
        elif hr is None and ac_hr is not None and ac_strength >= 0.35:
            hr = float(ac_hr)

        # Incorporate personal self-learnt baseline anchor for elevated accuracy
        if personal_baseline_hr is not None and 45.0 <= personal_baseline_hr <= 120.0:
            if hr is not None:
                if motion_index > 0.06 or pulse_quality < 0.65:
                    prior_w = min(0.35, max(0.08, float(motion_index * 1.5 + (1.0 - pulse_quality) * 0.25)))
                    hr = float(round((1.0 - prior_w) * hr + prior_w * personal_baseline_hr, 1))
            elif pulse_quality >= 0.35 and motion_index < 0.25:
                hr = float(round(personal_baseline_hr, 1))

        # Reconstruct valid inter-beat intervals from the detected peak times
        # for HRV; _peaks() keeps its internal filtering private.
        ibi = np.diff(np.asarray(peaks, dtype=float)) if len(peaks) >= 2 else np.array([], dtype=float)
        if ibi.size:
            ibi = ibi[(ibi >= 60.0 / MAX_HR_BPM) & (ibi <= 60.0 / MIN_HR_BPM)]
        if ibi.size >= 2:
            med = float(np.median(ibi))
            clean = ibi[np.abs(ibi - med) <= 0.25 * med]
            if clean.size < 2:
                clean = ibi
            self.last_ibi_s = clean.tolist()
        else:
            self.last_ibi_s = []

        # Motion is a reliability penalty, not a physiological value.
        motion_penalty = clamp(1.0 - float(motion_index) / 1.2, 0.0, 1.0)
        q = float(clamp(0.75 * pulse_quality + 0.25 * motion_penalty, 0.0, 1.0))

        if q < 0.45:
            hr = None
        if hr is not None:
            hr = self._stabilize_hr(hr, now_ts)
        else:
            self._stabilize_hr(None, now_ts)

        hrv = (
            hrv_time_domain(self.last_ibi_s)
            if q >= 0.70 and len(self.last_ibi_s) >= 10
            else {"rmssd_ms": None, "sdnn_ms": None, "pnn50_pct": None}
        )
        if q < 0.70:
            hrv = {"rmssd_ms": None, "sdnn_ms": None, "pnn50_pct": None}

        raw = np.asarray(list(self.raw)[-max(10, int(fs_eff * 12)):], dtype=float)
        amplitude = None
        if raw.size >= 10 and np.isfinite(raw).all():
            amplitude = float(np.percentile(raw, 95) - np.percentile(raw, 5))

        return {
            "hr_bpm": hr,
            "rmssd_ms": hrv.get("rmssd_ms"),
            "sdnn_ms": hrv.get("sdnn_ms"),
            "pnn50_pct": hrv.get("pnn50_pct"),
            "ppg_pulse_amplitude": amplitude,
            "ppg_quality": q,
        }
