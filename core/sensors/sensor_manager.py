"""
Modular Sensor Manager for ENDO-TWIN NEXUS.
Monitors individual hardware sensors (Analog PPG, GSR, DS18B20, MPU6050, BME280, BH1750),
tracks detection state, handles missing sensors gracefully, and provides diagnostic reporting.
"""

from __future__ import annotations

import time
import math
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


@dataclass
class SensorDescriptor:
    name: str
    sensor_id: str
    pin_or_bus: str
    power: str
    protocol: str
    is_optional: bool = False
    detected: bool = False
    status: str = "Not detected"
    quality: float = 0.0
    last_sample_time: float = 0.0
    diagnostic: str = "Awaiting hardware handshake..."
    metrics: List[str] = field(default_factory=list)


class ModularSensorManager:
    """Manages individual sensor detection, timeouts, and graceful missing-sensor fallbacks."""

    def __init__(self, mode: str = "live"):
        self.mode = mode
        self.sensors: Dict[str, SensorDescriptor] = {
            "ppg": SensorDescriptor(
                name="MAX30102 Optical PPG Sensor",
                sensor_id="ppg",
                pin_or_bus="I2C SDA: GPIO8, SCL: GPIO9 (0x57)",
                power="3.3V",
                protocol="I2C",
                is_optional=False,
                metrics=["hr_bpm", "rmssd_ms", "sdnn_ms", "spo2_pct", "ppg_quality"],
            ),
            "mpu6050": SensorDescriptor(
                name="MPU6050 6-DoF IMU",
                sensor_id="mpu6050",
                pin_or_bus="I2C SDA: GPIO8, SCL: GPIO9 (0x68)",
                power="3.3V",
                protocol="I2C",
                is_optional=False,
                metrics=["motion_index", "activity_level", "ax_g", "ay_g", "az_g"],
            ),
            "gsr": SensorDescriptor(
                name="Galvanic Skin Response (GSR/EDA)",
                sensor_id="gsr",
                pin_or_bus="GPIO5 (ADC1_CH4)",
                power="3.3V",
                protocol="Analog ADC",
                is_optional=True,
                metrics=["gsr_tonic", "gsr_phasic_per_min", "gsr_raw"],
            ),
            "ds18b20": SensorDescriptor(
                name="DS18B20 Precision Skin Temp",
                sensor_id="ds18b20",
                pin_or_bus="GPIO6 (OneWire Bus)",
                power="3.3V",
                protocol="1-Wire",
                is_optional=False,
                metrics=["skin_temp_c"],
            ),
            "bme280": SensorDescriptor(
                name="BME280 Environmental Sensor",
                sensor_id="bme280",
                pin_or_bus="I2C SDA: GPIO8, SCL: GPIO9 (0x76)",
                power="3.3V",
                protocol="I2C",
                is_optional=True,
                metrics=["room_temp_c", "humidity_pct", "pressure_hpa"],
            ),
            "bh1750": SensorDescriptor(
                name="BH1750 Ambient Light Sensor",
                sensor_id="bh1750",
                pin_or_bus="I2C SDA: GPIO8, SCL: GPIO9 (0x23)",
                power="3.3V",
                protocol="I2C",
                is_optional=True,
                metrics=["lux"],
            ),
        }
        self.last_update = 0.0

    def update_from_sample(self, sample: Any, feature_row: Optional[Dict[str, Any]] = None) -> None:
        """Update sensor status flags based on incoming hardware telemetry."""
        now = time.time()
        self.last_update = now
        status_flags = getattr(sample, "status_flags", [])
        status_int = int(getattr(sample, "status", 0))

        # Check PPG
        ppg = self.sensors["ppg"]
        ppg_val = getattr(sample, "analog_ppg_raw", None) or getattr(sample, "ir", None)
        is_digital = getattr(sample, "ir", -1) > 0 or getattr(sample, "ppg_mode", "") == "digital_max30102"
        if ppg_val is not None and ppg_val > 0:
            ppg.detected = True
            ppg.last_sample_time = now
            ppg_q = feature_row.get("ppg_quality", 0.0) if feature_row else 0.8
            ppg.quality = float(ppg_q)
            if status_int & (1 << 0):  # ST_PPG_LOW / ABSENT
                ppg.status = "No finger / Low signal"
                ppg.diagnostic = "MAX30102 detected, but finger is absent or signal is low. Place finger over optical sensor." if is_digital else "Analog PPG detected, but signal amplitude is low. Check wrist placement."
            elif status_int & (1 << 1):  # ST_PPG_SAT
                ppg.status = "Saturated"
                ppg.diagnostic = "MAX30102 optical sensor saturated. Reduce ambient light or adjust pressure." if is_digital else "Analog PPG is saturated (ADC ceiling). Adjust sensor strap."
            else:
                ppg.status = "Active & Streaming"
                ppg.diagnostic = f"MAX30102 optical plethysmogram valid. Signal quality: {int(ppg.quality * 100)}%" if is_digital else f"PPG waveform valid. Signal quality: {int(ppg.quality * 100)}%"
        else:
            ppg.detected = False
            ppg.status = "Sensor unavailable"
            ppg.diagnostic = "MAX30102 sensor (I2C 0x57) not detected or disconnected." if is_digital else "PPG sensor not detected or disconnected."

        # Check MPU6050
        mpu = self.sensors["mpu6050"]
        ax = getattr(sample, "ax_g", None)
        if status_int & (1 << 2):  # ST_MPU_ERR
            mpu.detected = False
            mpu.status = "Not detected"
            mpu.diagnostic = "MPU6050 Status: Not detected\nI2C scan: address 0x68 not found"
            mpu.quality = 0.0
        elif ax is not None and not (ax == 0.0 and getattr(sample, "ay_g", 0) == 0.0 and getattr(sample, "az_g", 0) == 0.0):
            mpu.detected = True
            mpu.status = "Active & Streaming"
            mpu.last_sample_time = now
            mpu.quality = 1.0
            mpu.diagnostic = "MPU6050 6-DoF active on I2C address 0x68."
        else:
            mpu.detected = False
            mpu.status = "Not detected"
            mpu.diagnostic = "MPU6050 Status: Not detected; I2C scan: address 0x68 not found."

        # Check GSR
        gsr = self.sensors["gsr"]
        gsr_val = getattr(sample, "gsr_raw", None)
        if gsr_val is not None and 10 < gsr_val < 4080:
            gsr.detected = True
            gsr.status = "Active & Streaming"
            gsr.last_sample_time = now
            gsr.quality = 1.0
            gsr.diagnostic = f"GSR electrodes conducting. Raw ADC: {gsr_val}"
        elif status_int & (1 << 4):
            gsr.detected = True
            gsr.status = "Electrode open/saturated"
            gsr.diagnostic = "GSR electrode open circuit or saturated. Dependent calculations paused."
            gsr.quality = 0.0
        else:
            gsr.detected = False
            gsr.status = "Not connected"
            gsr.diagnostic = "Optional GSR sensor (GPIO5) not connected. Dependent calculations gracefully disabled."
            gsr.quality = 0.0

        # Check DS18B20 Skin Temp
        skin = self.sensors["ds18b20"]
        st = getattr(sample, "skin_temp_c", None) or getattr(sample, "temp_c", None)
        if (
            st is not None
            and math.isfinite(float(st))
            and 18.0 <= float(st) <= 44.0
            and abs(float(st) - 85.0) > 0.5
            and abs(float(st) - (-127.0)) > 0.5
        ):
            skin.detected = True
            skin.status = "Active & Streaming"
            skin.last_sample_time = now
            skin.quality = 1.0
            skin.diagnostic = f"DS18B20 temperature: {float(st):.2f}°C on OneWire GPIO6."
        elif status_int & (1 << 3):
            skin.detected = False
            skin.status = "Bus error"
            skin.diagnostic = "DS18B20 OneWire bus error (GPIO6). Check pull-up resistor."
            skin.quality = 0.0
        else:
            skin.detected = False
            skin.status = "Sensor unavailable"
            skin.diagnostic = "DS18B20 skin temperature sensor not connected."
            skin.quality = 0.0

        # Check BME280
        bme = self.sensors["bme280"]
        rt = getattr(sample, "room_temp_c", None)
        hum = getattr(sample, "humidity_pct", None)
        pr = getattr(sample, "pressure_hpa", None)
        has_bme_data = any(v is not None and math.isfinite(float(v)) for v in (rt, hum, pr))
        if (status_int & (1 << 8)) and not has_bme_data:
            bme.detected = False
            bme.status = "Not connected"
            bme.diagnostic = "Optional BME280 sensor not detected (I2C 0x76 / 0x77)."
            bme.quality = 0.0
        elif has_bme_data:
            bme.detected = True
            bme.status = "Active & Streaming"
            bme.last_sample_time = now
            bme.quality = 1.0
            r_str = f"{float(rt):.1f}°C" if rt is not None and math.isfinite(float(rt)) else "—"
            h_str = f"{float(hum):.0f}% RH" if hum is not None and math.isfinite(float(hum)) else "—"
            p_str = f"{float(pr):.1f} hPa" if pr is not None and math.isfinite(float(pr)) else "—"
            bme.diagnostic = f"BME280 active: {r_str}, {h_str}, {p_str}."
        else:
            bme.detected = False
            bme.status = "Not connected"
            bme.diagnostic = "Optional environmental BME280 not connected."
            bme.quality = 0.0

        # Check BH1750
        bh = self.sensors["bh1750"]
        lux = getattr(sample, "lux", None)
        if status_int & (1 << 9):
            bh.detected = False
            bh.status = "Not connected"
            bh.diagnostic = "Optional BH1750 light sensor not detected (I2C 0x23)."
            bh.quality = 0.0
        elif lux is not None and math.isfinite(float(lux)) and float(lux) >= 0.0:
            bh.detected = True
            bh.status = "Active & Streaming"
            bh.last_sample_time = now
            bh.quality = 1.0
            bh.diagnostic = f"BH1750 ambient light: {float(lux):.1f} Lux."
        else:
            bh.detected = False
            bh.status = "Not connected"
            bh.diagnostic = "Optional BH1750 light sensor not connected."
            bh.quality = 0.0

    def get_summary(self) -> Dict[str, Any]:
        """Return structured summary for UI widgets."""
        total = len(self.sensors)
        detected_count = sum(1 for s in self.sensors.values() if s.detected)
        active_optional = sum(1 for s in self.sensors.values() if s.detected and s.is_optional)
        return {
            "total_sensors": total,
            "detected_count": detected_count,
            "all_critical_present": self.sensors["ppg"].detected,
            "sensors": {k: {
                "name": s.name,
                "pin": s.pin_or_bus,
                "detected": s.detected,
                "status": s.status,
                "quality": s.quality,
                "diagnostic": s.diagnostic,
                "is_optional": s.is_optional,
            } for k, s in self.sensors.items()}
        }
