"""Arduino serial packet parsing.

Supported packets:

Legacy UNO:
$CP,ms,ir,red,ax,ay,az,gx,gy,gz,tempC,gsr,lux,status,crc

Enhanced Mega:
$CP2,ms,ir,red,ax,ay,az,gx,gy,gz,temp0,temp1,gsr,micRaw,micRms,micPitch,ecg,fsr,lux,roomT,hum,press,buttons,status,crc

CRC is XOR of all characters in the payload before the final comma.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any

from src.data_models import SensorSample


@dataclass
class PPGCalibrationEvent:
    profile_id: str
    baseline_adc: float
    noise_sd: float
    peak_to_peak: float
    quality: float
    wearable_event_ms: int


class PacketParseError(ValueError):
    pass


def xor_crc_ascii(text: str) -> int:
    c = 0
    for ch in text:
        c ^= ord(ch)
    return c & 0xFF


def _safe_int(val: Any, default: int = 0) -> int:
    try:
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else int(f)
    except (ValueError, TypeError):
        return default


def _safe_float(val: Any, default: float = float("nan")) -> float:
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


@dataclass
class PacketParser:
    require_crc: bool = True

    def parse_calibration_event(self, raw: str) -> PPGCalibrationEvent:
        parts = raw.strip().split(",")
        if len(parts) != 7 or parts[0] != "$PCAL":
            raise PacketParseError("invalid $PCAL event")
        try:
            return PPGCalibrationEvent(
                profile_id=parts[1], baseline_adc=float(parts[2]), noise_sd=float(parts[3]),
                peak_to_peak=float(parts[4]), quality=float(parts[5]), wearable_event_ms=int(parts[6])
            )
        except (ValueError, IndexError) as exc:
            raise PacketParseError(f"invalid $PCAL values: {exc}") from exc

    def parse(self, line: str) -> SensorSample:
        raw = line.strip()
        if not raw:
            raise PacketParseError("empty line")
        if raw.startswith("$CP3,"):
            return self._parse_cp3(raw)
        if raw.startswith("$CP2,"):
            return self._parse_cp2(raw)
        if raw.startswith("$CP,"):
            return self._parse_cp(raw)
        raise PacketParseError(f"bad prefix: {raw[:8]}")

    def _verify_crc(self, parts: list[str], expected_without_crc: int | None = None) -> None:
        if len(parts) < 2:
            raise PacketParseError("too few fields")
        payload = ",".join(parts[:-1])
        try:
            received_crc = int(parts[-1], 16)
        except ValueError as exc:
            raise PacketParseError("invalid crc field") from exc
        calc = xor_crc_ascii(payload)
        if self.require_crc and received_crc != calc:
            raise PacketParseError(f"crc mismatch: received={received_crc:02X} calc={calc:02X}")

    def _parse_cp(self, raw: str) -> SensorSample:
        parts = raw.split(",")
        if len(parts) != 15:
            raise PacketParseError(f"legacy $CP expected 15 fields, got {len(parts)}")
        self._verify_crc(parts)
        try:
            return SensorSample(
                timestamp_s=time.time(),
                ms=_safe_int(parts[1]),
                ir=_safe_int(parts[2]),
                red=_safe_int(parts[3]),
                ax_g=_safe_float(parts[4]),
                ay_g=_safe_float(parts[5]),
                az_g=_safe_float(parts[6]),
                gx_dps=_safe_float(parts[7]),
                gy_dps=_safe_float(parts[8]),
                gz_dps=_safe_float(parts[9]),
                temp_c=_safe_float(parts[10]),
                gsr_raw=_safe_int(parts[11]),
                lux=_safe_float(parts[12]),
                status=_safe_int(parts[13]),
                source="serial",
            )
        except (ValueError, IndexError) as exc:
            raise PacketParseError(f"numeric conversion failed: {exc}") from exc

    def _parse_cp3(self, raw: str) -> SensorSample:
        """Parse the primary ESP32-S3 wearable frame.

        Supports both:
        - 18 fields: $CP3,ms,ir,red,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc (MAX30102 digital)
        - 17 fields: $CP3,ms,ppg_raw,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc
        """
        parts = raw.split(",")
        if len(parts) not in (17, 18):
            raise PacketParseError(f"wearable $CP3 expected 17 or 18 fields, got {len(parts)}")
        self._verify_crc(parts)
        try:
            if len(parts) == 18:
                return SensorSample(
                    timestamp_s=time.time(),
                    ms=_safe_int(parts[1]),
                    ir=_safe_int(parts[2]),
                    red=_safe_int(parts[3]),
                    analog_ppg_raw=None,
                    ppg_mode="digital_max30102",
                    gsr_raw=_safe_int(parts[4]),
                    ax_g=_safe_float(parts[5]),
                    ay_g=_safe_float(parts[6]),
                    az_g=_safe_float(parts[7]),
                    gx_dps=_safe_float(parts[8]),
                    gy_dps=_safe_float(parts[9]),
                    gz_dps=_safe_float(parts[10]),
                    temp_c=_safe_float(parts[11]),
                    temp1_c=float("nan"),
                    room_temp_c=_safe_float(parts[12]),
                    humidity_pct=_safe_float(parts[13]),
                    pressure_hpa=_safe_float(parts[14]),
                    lux=_safe_float(parts[15]),
                    ecg_raw=-1,
                    fsr_raw=-1,
                    mic_raw=-1,
                    mic_rms=0.0,
                    mic_pitch_hz=0.0,
                    buttons=0,
                    status=_safe_int(parts[16]),
                    source="serial-wearable-max30102",
                )
            else:
                val = _safe_float(parts[2], default=0.0)
                is_digital = val > 4095.0
                return SensorSample(
                    timestamp_s=time.time(),
                    ms=_safe_int(parts[1]),
                    ir=_safe_int(val) if is_digital else -1,
                    red=_safe_int(val) if is_digital else -1,
                    analog_ppg_raw=None if is_digital else val,
                    ppg_mode="digital_max30102" if is_digital else "analog",
                    gsr_raw=_safe_int(parts[3]),
                    ax_g=_safe_float(parts[4]),
                    ay_g=_safe_float(parts[5]),
                    az_g=_safe_float(parts[6]),
                    gx_dps=_safe_float(parts[7]),
                    gy_dps=_safe_float(parts[8]),
                    gz_dps=_safe_float(parts[9]),
                    temp_c=_safe_float(parts[10]),
                    temp1_c=float("nan"),
                    room_temp_c=_safe_float(parts[11]),
                    humidity_pct=_safe_float(parts[12]),
                    pressure_hpa=_safe_float(parts[13]),
                    lux=_safe_float(parts[14]),
                    ecg_raw=-1,
                    fsr_raw=-1,
                    mic_raw=-1,
                    mic_rms=0.0,
                    mic_pitch_hz=0.0,
                    buttons=0,
                    status=_safe_int(parts[15]),
                    source="serial-wearable-max30102" if is_digital else "serial-wearable-analog",
                )
        except (ValueError, IndexError) as exc:
            raise PacketParseError(f"numeric conversion failed: {exc}") from exc

    def _parse_cp2(self, raw: str) -> SensorSample:
        parts = raw.split(",")
        if len(parts) != 25:
            raise PacketParseError(f"enhanced $CP2 expected 25 fields, got {len(parts)}")
        self._verify_crc(parts)
        try:
            return SensorSample(
                timestamp_s=time.time(),
                ms=_safe_int(parts[1]),
                ir=_safe_int(parts[2]),
                red=_safe_int(parts[3]),
                ax_g=_safe_float(parts[4]),
                ay_g=_safe_float(parts[5]),
                az_g=_safe_float(parts[6]),
                gx_dps=_safe_float(parts[7]),
                gy_dps=_safe_float(parts[8]),
                gz_dps=_safe_float(parts[9]),
                temp_c=_safe_float(parts[10]),
                temp1_c=_safe_float(parts[11]),
                gsr_raw=_safe_int(parts[12]),
                mic_raw=_safe_int(parts[13], -1),
                mic_rms=_safe_float(parts[14], 0.0),
                mic_pitch_hz=_safe_float(parts[15], 0.0),
                ecg_raw=_safe_int(parts[16], -1),
                fsr_raw=_safe_int(parts[17], -1),
                lux=_safe_float(parts[18]),
                room_temp_c=_safe_float(parts[19]),
                humidity_pct=_safe_float(parts[20]),
                pressure_hpa=_safe_float(parts[21]),
                buttons=_safe_int(parts[22]),
                status=_safe_int(parts[23]),
                source="serial-usb",
            )
        except (ValueError, IndexError) as exc:
            raise PacketParseError(f"numeric conversion failed: {exc}") from exc


def decode_status_flags(status: int) -> list[str]:
    labels = [
        "PPG finger absent",
        "PPG saturated",
        "MPU6050 error",
        "DS18B20 error",
        "GSR saturated",
        "I2C error",
        "Low signal quality",
        "ECG leads off",
        "BME280 error",
        "OLED error",
        "Microphone low signal",
        "FSR pressure artifact",
    ]
    return [labels[i] for i in range(min(len(labels), 16)) if status & (1 << i)]
