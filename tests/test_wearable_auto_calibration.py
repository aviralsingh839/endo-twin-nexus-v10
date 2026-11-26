from __future__ import annotations

import math
import time

import numpy as np

from src.core.raw_calibration import RawAutoCalibrator
from src.data_models import SensorSample
from src.serial_io.packet_parser import PacketParser, xor_crc_ascii
from src.signal_processing.analog_ppg import AnalogPPGProcessor
from src.disease_modules.pcos_complications import PCOSComplicationContextEngine


def _sample(**kw):
    data = dict(
        timestamp_s=time.time(), ms=1, ir=-1, red=-1,
        ax_g=0.01, ay_g=-0.01, az_g=1.01,
        gx_dps=0.2, gy_dps=-0.1, gz_dps=0.1,
        temp_c=float("nan"), gsr_raw=1600, lux=120.0,
        analog_ppg_raw=2048.0, room_temp_c=29.0,
        humidity_pct=45.0, pressure_hpa=1008.0,
    )
    data.update(kw)
    return SensorSample(**data)


def test_cp3_packet_parser_round_trip():
    payload = "$CP3,123,2050,1600,0.01,-0.01,1.01,0.2,-0.1,0.1,36.5,29.0,45.0,1008.0,120.0,0"
    line = f"{payload},{xor_crc_ascii(payload):02X}"
    sample = PacketParser(require_crc=True).parse(line)
    assert sample.analog_ppg_raw == 2050.0
    assert sample.gsr_raw == 1600
    assert sample.room_temp_c == 29.0


def test_calibrator_ready_and_transform():
    cal = RawAutoCalibrator(warmup_s=0.0, min_samples=20)
    for i in range(60):
        cal.update(_sample(ms=i, analog_ppg_raw=2048 + 3 * math.sin(i / 5), gsr_raw=1600 + (i % 3)))
    assert cal.ready_fraction >= 0.75
    z = cal.transform_value("analog_ppg_raw", 2050)
    assert z is not None and abs(float(z)) < 3.0


def test_analog_ppg_has_bounded_quality_and_hr():
    p = AnalogPPGProcessor(fs_hz=20)
    start = time.time()
    for i in range(20 * 25):
        t = i / 20.0
        pulse = 2048 + 500 * math.sin(2 * math.pi * 1.2 * t)
        p.add_sample(start + t, pulse)
    f = p.features(motion_index=0.0)
    assert f["hr_bpm"] is None or 60 <= f["hr_bpm"] <= 90
    assert 0.0 <= f["ppg_quality"] <= 1.0


def test_complications_are_context_not_probability():
    engine = PCOSComplicationContextEngine()
    rows = engine.evaluate({"age_years": 25, "bmi": 24.0}, None)
    assert rows
    assert all("probability" not in str(r).lower() for r in rows)


def test_cp3_max30102_18_fields_round_trip():
    # Format: $CP3,ms,ir,red,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status
    payload = "$CP3,54321,112500,98400,1450,0.02,-0.03,0.99,0.1,-0.2,0.05,34.20,23.50,58.2,1012.3,150.0,0"
    line = f"{payload},{xor_crc_ascii(payload):02X}"
    sample = PacketParser(require_crc=True).parse(line)
    assert sample.ir == 112500
    assert sample.red == 98400
    assert sample.analog_ppg_raw is None
    assert sample.ppg_mode == "digital_max30102"
    assert sample.gsr_raw == 1450
    assert sample.room_temp_c == 23.50
    assert sample.humidity_pct == 58.2
    assert sample.pressure_hpa == 1012.3


def test_cp3_max30102_17_fields_digital_detection():
    # If field 2 has high value (>4095), it is detected as digital MAX30102 IR
    payload = "$CP3,54321,118000,1450,0.02,-0.03,0.99,0.1,-0.2,0.05,34.20,23.50,58.2,1012.3,150.0,0"
    line = f"{payload},{xor_crc_ascii(payload):02X}"
    sample = PacketParser(require_crc=True).parse(line)
    assert sample.ir == 118000
    assert sample.red == 118000
    assert sample.analog_ppg_raw is None
    assert sample.ppg_mode == "digital_max30102"


def _synth_max30102(hr_bpm: float, fs: float = 20.0, dur: float = 20.0,
                    resp_amp: float = 2.0, resp_hz: float = 0.25,
                    alt_mod: float = 0.25, notch: float = 0.3,
                    jitter: float = 0.0, spike: bool = False):
    rng = np.random.default_rng(123)
    n = int(fs * dur)
    t = np.arange(n) / fs
    if jitter > 0:
        t = np.maximum.accumulate(t + rng.uniform(-jitter, jitter, size=n))
    f = hr_bpm / 60.0
    cardiac = np.sin(2 * np.pi * f * t) + notch * np.sin(4 * np.pi * f * t - 0.8)
    mod = 1.0 + alt_mod * np.sin(np.pi * f * t)
    resp = resp_amp * np.sin(2 * np.pi * resp_hz * t)
    ir = 100000.0 + 1200.0 * (cardiac * mod + resp) + rng.normal(0, 50, size=n)
    red = 90000.0 + 900.0 * (cardiac * mod + resp) + rng.normal(0, 40, size=n)
    if spike:
        ir[n // 2] += 18000.0
    return t, ir, red


def test_ppg_adapts_to_20hz_stream_even_with_50hz_default():
    from src.signal_processing.ppg import PPGProcessor

    t, ir, red = _synth_max30102(90.0, fs=20.0, resp_amp=2.0, alt_mod=0.20)
    p = PPGProcessor(fs_hz=50.0)  # default PPG_FS_HZ mismatch vs 20 Hz wearable
    for ti, iri, redi in zip(t, ir, red):
        p.add_sample(float(ti), int(iri), int(redi))
    f = p.features(motion_index=0.0)
    assert f["hr_bpm"] is not None
    assert abs(f["hr_bpm"] - 90.0) <= 4.0


def test_ppg_rejects_half_rate_subharmonic_lock():
    from src.signal_processing.ppg import PPGProcessor

    # 86 BPM with strong 0.72 Hz (~43 BPM) drift and 2-beat alternans must not lock to ~43 BPM
    t, ir, red = _synth_max30102(86.0, fs=20.0, resp_amp=2.5, resp_hz=0.72, alt_mod=0.35)
    p = PPGProcessor(fs_hz=20.0)
    for ti, iri, redi in zip(t, ir, red):
        p.add_sample(float(ti), int(iri), int(redi))
    f = p.features(motion_index=0.0)
    assert f["hr_bpm"] is not None
    assert abs(f["hr_bpm"] - 86.0) <= 4.0


def test_ppg_handles_jitter_motion_spike_and_no_finger_honestly():
    from src.signal_processing.ppg import PPGProcessor

    t, ir, red = _synth_max30102(80.0, fs=14.0, jitter=0.008, spike=True)
    p = PPGProcessor(fs_hz=20.0)
    for ti, iri, redi in zip(t, ir, red):
        p.add_sample(float(ti), int(iri), int(redi))
    f = p.features(motion_index=0.0)
    assert f["hr_bpm"] is not None
    assert abs(f["hr_bpm"] - 80.0) <= 4.0

    # No finger present -> must return None (never fabricate HR)
    p_empty = PPGProcessor(fs_hz=20.0)
    for i in range(300):
        p_empty.add_sample(i / 20.0, 1200, 1100)
    f_empty = p_empty.features(motion_index=0.0)
    assert f_empty["hr_bpm"] is None
    assert f_empty["ppg_quality"] == 0.0


