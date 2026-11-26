"""Environmental telemetry processing for BME280 and BH1750 sensors.

Calculates:
- Skin-to-ambient thermal gradient (Delta T = T_skin - T_room)
- Apparent temperature / Heat Index (Steadman & Rothfusz equations)
- Bedroom & ambient environmental comfort score (ASHRAE 55 microclimate)
- Barometric pressure trend (rate of pressure change in hPa/h) & weather strain
- Circadian photobiology: Melatonin suppression risk & night light exposure score (BH1750 lux)
- Photoperiod alignment & daytime photic adequacy
"""
from __future__ import annotations

import datetime
import math
import time
from collections import deque
from typing import Deque, Dict, Optional, Tuple

import numpy as np

from src.utils.math_utils import clamp, rescale_0_100, safe_mean


class EnvironmentalProcessor:
    """Processor for ambient room telemetry (BME280) and illuminance (BH1750)."""

    def __init__(self, history_s: float = 24 * 3600):
        self.maxlen = int(history_s)  # Assuming ~1 Hz update rate
        self.times: Deque[float] = deque(maxlen=self.maxlen)
        self.room_temp: Deque[float] = deque(maxlen=self.maxlen)
        self.humidity: Deque[float] = deque(maxlen=self.maxlen)
        self.pressure: Deque[float] = deque(maxlen=self.maxlen)
        self.lux: Deque[float] = deque(maxlen=self.maxlen)
        self.skin_temp: Deque[float] = deque(maxlen=self.maxlen)

        # Exponentially smoothed states for noise resilience
        self._smooth_room_t: Optional[float] = None
        self._smooth_hum: Optional[float] = None
        self._smooth_press: Optional[float] = None
        self._smooth_lux: Optional[float] = None

    def add_sample(
        self,
        timestamp_s: float,
        room_temp_c: Optional[float] = None,
        humidity_pct: Optional[float] = None,
        pressure_hpa: Optional[float] = None,
        lux: Optional[float] = None,
        skin_temp_c: Optional[float] = None,
    ) -> None:
        """Add environmental sample with validity filtering."""
        ts = float(timestamp_s)
        self.times.append(ts)

        # 1. Room temperature validation (-20°C to +60°C)
        if room_temp_c is not None and math.isfinite(float(room_temp_c)) and -20.0 <= float(room_temp_c) <= 60.0:
            rt = float(room_temp_c)
            self.room_temp.append(rt)
            self._smooth_room_t = rt if self._smooth_room_t is None else 0.85 * self._smooth_room_t + 0.15 * rt
        elif self.room_temp:
            self.room_temp.append(self.room_temp[-1])

        # 2. Relative humidity validation (0% to 100%)
        if humidity_pct is not None and math.isfinite(float(humidity_pct)) and 0.0 <= float(humidity_pct) <= 100.0:
            rh = float(humidity_pct)
            self.humidity.append(rh)
            self._smooth_hum = rh if self._smooth_hum is None else 0.85 * self._smooth_hum + 0.15 * rh
        elif self.humidity:
            self.humidity.append(self.humidity[-1])

        # 3. Barometric pressure validation (300 hPa to 1200 hPa — matches BMP280/BME280 spec)
        if pressure_hpa is not None and math.isfinite(float(pressure_hpa)) and 300.0 <= float(pressure_hpa) <= 1200.0:
            p = float(pressure_hpa)
            self.pressure.append(p)
            self._smooth_press = p if self._smooth_press is None else 0.90 * self._smooth_press + 0.10 * p
        elif self.pressure:
            self.pressure.append(self.pressure[-1])

        # 4. Ambient lux validation (0 to 150,000 lux)
        if lux is not None and math.isfinite(float(lux)) and float(lux) >= 0.0:
            lx = float(lux)
            self.lux.append(lx)
            self._smooth_lux = lx if self._smooth_lux is None else 0.80 * self._smooth_lux + 0.20 * lx
        elif self.lux:
            self.lux.append(self.lux[-1])

        # 5. Skin temp for gradient tracking
        if skin_temp_c is not None and math.isfinite(float(skin_temp_c)) and 20.0 <= float(skin_temp_c) <= 43.0:
            self.skin_temp.append(float(skin_temp_c))
        elif self.skin_temp:
            self.skin_temp.append(self.skin_temp[-1])

    @staticmethod
    def compute_apparent_temperature(temp_c: float, humidity_pct: float) -> float:
        """Compute apparent temperature / Heat Index from ambient temperature and relative humidity.

        Uses the Steadman / Australian Bureau of Meteorology formulation with Rothfusz
        heat index transition for elevated temperatures.
        """
        t = float(temp_c)
        rh = float(humidity_pct)

        # Vapor pressure e (hPa) via Tetens equation
        e = (rh / 100.0) * 6.105 * math.exp((17.27 * t) / (237.7 + t))

        if t >= 26.5 and rh >= 40.0:
            # Rothfusz / NOAA Heat Index formulation
            hi = (
                -8.78469475556
                + 1.61139411 * t
                + 2.3385488388 * rh
                - 0.14611605 * t * rh
                - 0.012308094 * (t**2)
                - 0.0164248277778 * (rh**2)
                + 0.002211732 * (t**2) * rh
                + 0.00072546 * t * (rh**2)
                - 0.000003582 * (t**2) * (rh**2)
            )
            return round(float(hi), 1)

        # Steadman standard apparent temperature for indoor/ambient conditions (wind speed ~0 m/s indoors)
        apparent = t + 0.33 * e - 4.00
        return round(float(apparent), 1)

    @staticmethod
    def compute_thermal_gradient(skin_temp_c: Optional[float], room_temp_c: Optional[float]) -> Optional[float]:
        """Skin-to-ambient thermal gradient: Delta T = T_skin - T_room.

        Reflects peripheral vasodilation, peripheral heat dissipation capacity,
        and thermoregulatory vascular strain.
        """
        if skin_temp_c is None or room_temp_c is None:
            return None
        st = float(skin_temp_c)
        rt = float(room_temp_c)
        if not (math.isfinite(st) and math.isfinite(rt)):
            return None
        return round(st - rt, 2)

    @staticmethod
    def compute_environmental_comfort(room_temp_c: Optional[float], humidity_pct: Optional[float]) -> float:
        """Evaluate microclimate comfort score (0 - 100%) based on ASHRAE 55 and sleep physiology.

        Optimal sleeping/resting room temperature: 18.0°C to 22.5°C.
        Optimal relative humidity: 40.0% to 60.0%.
        """
        if room_temp_c is None:
            return 50.0

        t = float(room_temp_c)

        # Temperature score
        if 19.0 <= t <= 22.5:
            t_score = 100.0
        elif 17.0 <= t < 19.0:
            t_score = 100.0 - (19.0 - t) * 15.0  # mild cool
        elif 22.5 < t <= 25.0:
            t_score = 100.0 - (t - 22.5) * 15.0  # mild warm
        elif t < 17.0:
            t_score = max(0.0, 70.0 - (17.0 - t) * 10.0)  # cold room
        else:
            t_score = max(0.0, 62.5 - (t - 25.0) * 12.0)  # hot room

        if humidity_pct is None or not math.isfinite(float(humidity_pct)):
            return round(clamp(t_score, 0.0, 100.0), 1)

        rh = float(humidity_pct)

        # Humidity score
        if 40.0 <= rh <= 60.0:
            rh_score = 100.0
        elif 30.0 <= rh < 40.0:
            rh_score = 100.0 - (40.0 - rh) * 3.0  # slightly dry
        elif 60.0 < rh <= 70.0:
            rh_score = 100.0 - (rh - 60.0) * 3.0  # slightly humid
        elif rh < 30.0:
            rh_score = max(0.0, 70.0 - (30.0 - rh) * 3.5)  # dry air (mucosal irritation)
        else:
            rh_score = max(0.0, 70.0 - (rh - 70.0) * 4.0)  # muggy (sweat evaporation blocked)

        comfort = 0.60 * t_score + 0.40 * rh_score
        return float(round(clamp(comfort, 0.0, 100.0), 1))

    @staticmethod
    def compute_night_light_exposure(lux: Optional[float], timestamp_s: float) -> Tuple[float, str]:
        """Compute nighttime melatonin suppression risk from BH1750 lux.

        Circadian photobiology:
        - Human retina intrinsic photosensitive retinal ganglion cells (ipRGCs) express melanopsin
          which projects to the suprachiasmatic nucleus (SCN).
        - Evening/night lux > 10 initiates partial melatonin suppression.
        - Evening/night lux > 30-50 suppresses melatonin by >50%.
        - Evening/night lux > 100 causes severe acute melatonin suppression and phase delay.
        """
        if lux is None or not math.isfinite(float(lux)):
            return 0.0, "ambient light unmeasured"

        lx = max(0.0, float(lux))
        dt = datetime.datetime.fromtimestamp(timestamp_s)
        hour = dt.hour + dt.minute / 60.0

        # Night window: 21:30 to 06:30
        is_night = hour >= 21.5 or hour <= 6.5
        is_late_evening = 20.0 <= hour < 21.5

        if not is_night and not is_late_evening:
            # Daytime
            return 0.0, f"daytime photoperiod {lx:.1f} lx"

        if is_late_evening:
            # Pre-sleep melatonin onset window
            if lx <= 10.0:
                return 5.0, f"optimal dim pre-sleep light {lx:.1f} lx"
            elif lx <= 40.0:
                return 35.0, f"moderate evening light {lx:.1f} lx - mild melatonin delay"
            else:
                score = min(80.0, 40.0 + (lx - 40.0) * 0.4)
                return round(score, 1), f"elevated evening light {lx:.1f} lx - melatonin suppression risk"

        # Night sleeping hours (21:30 - 06:30)
        if lx <= 3.0:
            return 0.0, f"optimal dark bedroom {lx:.1f} lx"
        elif lx <= 15.0:
            return 25.0, f"dim nocturnal light {lx:.1f} lx"
        elif lx <= 50.0:
            score = 30.0 + (lx - 15.0) * 1.2
            return round(score, 1), f"moderate night light {lx:.1f} lx - disrupts sleep architecture"
        else:
            score = min(100.0, 72.0 + (lx - 50.0) * 0.3)
            return round(score, 1), f"severe night light exposure {lx:.1f} lx - acute melatonin suppression"

    @staticmethod
    def compute_photoperiod_alignment(lux: Optional[float], timestamp_s: float) -> float:
        """Score photoperiod alignment with natural circadian diurnal phase (0 - 100%)."""
        if lux is None or not math.isfinite(float(lux)):
            return 70.0

        lx = max(0.0, float(lux))
        dt = datetime.datetime.fromtimestamp(timestamp_s)
        hour = dt.hour + dt.minute / 60.0

        # Expected lux profile: low at night (<10), moderate to high during day (>150)
        if 8.0 <= hour <= 18.0:
            # Daytime: higher lux indicates good daylight entrainment
            if lx >= 300.0:
                return 100.0
            elif lx >= 100.0:
                return 80.0 + (lx - 100.0) / 200.0 * 20.0
            else:
                # Dim indoor light in the daytime
                return max(40.0, 40.0 + (lx / 100.0) * 40.0)
        elif hour >= 22.0 or hour <= 6.0:
            # Nighttime: low lux indicates good alignment
            if lx <= 5.0:
                return 100.0
            elif lx <= 30.0:
                return max(50.0, 100.0 - (lx - 5.0) * 2.0)
            else:
                return max(15.0, 50.0 - (lx - 30.0) * 0.5)
        else:
            # Dawn/Dusk transition
            return 80.0

    def compute_pressure_trend(self, window_s: float = 3600.0) -> Tuple[float, float]:
        """Calculate barometric trend (hPa/hr) and autonomic weather strain score (0-100%).

        Sudden drops in atmospheric pressure (>1.5 hPa/h) trigger barometric autonomic
        strain, vascular reactivity, and migraine susceptibility.
        """
        if len(self.pressure) < 5:
            return 0.0, 0.0

        t = np.asarray(self.times)
        p = np.asarray(self.pressure)
        now_ts = t[-1]
        mask = t >= (now_ts - window_s)
        tw = t[mask]
        pw = p[mask]

        if pw.size < 5 or (tw[-1] - tw[0]) < 60.0:
            return 0.0, 0.0

        # Linear fit: hPa per second -> hPa per hour
        dt_hours = (tw - tw[0]) / 3600.0
        if np.ptp(dt_hours) < 0.01:
            return 0.0, 0.0

        slope_hpa_per_h = float(np.polyfit(dt_hours, pw, 1)[0])

        # Weather strain score
        # Falling barometer is primary stressor:
        if slope_hpa_per_h < -2.0:
            strain = min(100.0, 50.0 + abs(slope_hpa_per_h + 2.0) * 25.0)
        elif slope_hpa_per_h < -1.0:
            strain = abs(slope_hpa_per_h) * 25.0
        elif slope_hpa_per_h > 2.5:
            strain = min(60.0, (slope_hpa_per_h - 2.5) * 20.0)
        else:
            strain = 0.0

        return round(slope_hpa_per_h, 2), round(clamp(strain, 0.0, 100.0), 1)

    def features(self, skin_temp_c: Optional[float] = None, window_s: float = 300.0) -> Dict[str, Optional[float]]:
        """Compute complete environmental feature snapshot."""
        now_ts = self.times[-1] if self.times else time.time()
        room_t = round(self._smooth_room_t, 2) if self._smooth_room_t is not None else (self.room_temp[-1] if self.room_temp else None)
        hum = round(self._smooth_hum, 1) if self._smooth_hum is not None else (self.humidity[-1] if self.humidity else None)
        press = round(self._smooth_press, 1) if self._smooth_press is not None else (self.pressure[-1] if self.pressure else None)
        lx = round(self._smooth_lux, 1) if self._smooth_lux is not None else (self.lux[-1] if self.lux else None)

        st = skin_temp_c if skin_temp_c is not None else (self.skin_temp[-1] if self.skin_temp else None)

        # 1. Apparent temperature
        apparent_t = self.compute_apparent_temperature(room_t, hum) if (room_t is not None and hum is not None) else None

        # 2. Thermal gradient
        gradient = self.compute_thermal_gradient(st, room_t)

        # 3. Environmental comfort score
        comfort = self.compute_environmental_comfort(room_t, hum)

        # 4. Night light exposure score & description
        night_light_score, night_light_desc = self.compute_night_light_exposure(lx, now_ts)

        # 5. Photoperiod alignment
        alignment = self.compute_photoperiod_alignment(lx, now_ts)

        # 6. Barometric pressure trend and strain
        press_trend, baro_strain = self.compute_pressure_trend(window_s=3600.0)

        return {
            "room_temp_c": room_t,
            "humidity_pct": hum,
            "pressure_hpa": press,
            "lux": lx,
            "apparent_temp_c": apparent_t,
            "thermal_gradient_c": gradient,
            "environmental_comfort_score": comfort,
            "night_light_exposure_score": night_light_score,
            "night_light_desc": night_light_desc,
            "photoperiod_alignment_score": alignment,
            "pressure_trend_hpa_per_h": press_trend,
            "barometric_strain_score": baro_strain,
        }
