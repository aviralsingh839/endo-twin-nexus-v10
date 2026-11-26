"""Unit tests for ModularSensorManager and MPU6050, BME280, BH1750 calculations."""
from types import SimpleNamespace
import time

from core.sensors.sensor_manager import ModularSensorManager
from src.data_models import SensorSample
from src.signal_processing.environment import EnvironmentalProcessor
from src.core.feature_extraction import RealtimeFeatureExtractor
from src.core.shared_features import SharedFeatureExtractor
from src.disease_modules.sleep import SleepModule
from src.disease_modules.autonomic import AutonomicModule


def test_modular_sensor_detection_and_missing_fallback():
    mgr = ModularSensorManager()
    
    # 1. Test missing sensors fallback (initially all not detected)
    summary = mgr.get_summary()
    assert summary["total_sensors"] == 6
    assert summary["sensors"]["mpu6050"]["status"] == "Not detected"
    assert summary["sensors"]["gsr"]["is_optional"] is True
    assert summary["sensors"]["bme280"]["is_optional"] is True

    # 2. Feed a sample where only PPG and Temp are connected, MPU6050 has error flag (bit 2)
    sample = SimpleNamespace(
        analog_ppg_raw=2048.0,
        temp_c=36.5,
        gsr_raw=0,  # not connected
        ax_g=0.0,
        ay_g=0.0,
        az_g=0.0,
        status=1 << 2,  # ST_MPU_ERR
        lux=float("nan"),
        room_temp_c=float("nan"),
    )
    feature_row = {"ppg_quality": 0.85}

    mgr.update_from_sample(sample, feature_row)
    s = mgr.get_summary()["sensors"]

    # PPG detected and active
    assert s["ppg"]["detected"] is True
    assert s["ppg"]["status"] == "Active & Streaming"

    # Skin temp detected and active
    assert s["ds18b20"]["detected"] is True
    assert s["ds18b20"]["status"] == "Active & Streaming"

    # MPU6050 diagnostic formatted properly
    assert s["mpu6050"]["detected"] is False
    assert "0x68 not found" in s["mpu6050"]["diagnostic"]

    # Optional GSR and BME280 handled gracefully without crashing
    assert s["gsr"]["detected"] is False
    assert s["gsr"]["status"] == "Not connected"
    assert s["bme280"]["status"] == "Not connected"


def test_modular_sensor_active_streaming_all_working_sensors():
    """Verify all sensors are recognized as active when MPU6050, BME280 and BH1750 are streaming."""
    mgr = ModularSensorManager()
    sample = SimpleNamespace(
        analog_ppg_raw=2150.0,
        temp_c=33.5,
        gsr_raw=1240,
        ax_g=0.05,
        ay_g=0.12,
        az_g=0.98,
        status=0,  # all clean, no error flags
        lux=25.0,
        room_temp_c=22.4,
        humidity_pct=52.0,
        pressure_hpa=1012.5,
    )
    feature_row = {"ppg_quality": 0.92}
    mgr.update_from_sample(sample, feature_row)
    s = mgr.get_summary()["sensors"]

    assert s["ppg"]["detected"] is True
    assert s["mpu6050"]["detected"] is True
    assert s["mpu6050"]["status"] == "Active & Streaming"
    assert s["gsr"]["detected"] is True
    assert s["ds18b20"]["detected"] is True
    assert s["bme280"]["detected"] is True
    assert s["bme280"]["status"] == "Active & Streaming"
    assert s["bh1750"]["detected"] is True
    assert s["bh1750"]["status"] == "Active & Streaming"
    assert mgr.get_summary()["detected_count"] == 6


def test_environmental_processor_calculations():
    """Verify BME280 and BH1750 calculations: apparent temperature, thermal gradient, comfort, and night lux."""
    proc = EnvironmentalProcessor(history_s=3600)
    now = time.time()

    # Apparent temp / Heat Index
    at = proc.compute_apparent_temperature(24.0, 50.0)
    assert 20.0 <= at <= 30.0

    # Thermal gradient (Skin - Room)
    grad = proc.compute_thermal_gradient(skin_temp_c=34.0, room_temp_c=22.0)
    assert grad == 12.0

    # Environmental comfort score
    comfort_opt = proc.compute_environmental_comfort(21.5, 50.0)
    assert comfort_opt >= 95.0

    comfort_extreme = proc.compute_environmental_comfort(35.0, 85.0)
    assert comfort_extreme < 40.0

    # Night light exposure score (BH1750 lux)
    # Simulated night time (hour 23:00)
    import datetime
    night_ts = datetime.datetime(2026, 10, 14, 23, 15).timestamp()
    night_score_dark, _ = proc.compute_night_light_exposure(2.0, night_ts)
    assert night_score_dark == 0.0

    night_score_bright, desc = proc.compute_night_light_exposure(120.0, night_ts)
    assert night_score_bright >= 75.0
    assert "melatonin" in desc.lower()


def test_feature_extractor_with_working_sensors():
    """Verify RealtimeFeatureExtractor and SharedFeatureExtractor compute features from MPU6050, BME280, and BH1750."""
    ext = RealtimeFeatureExtractor()
    now = time.time()

    # Feed 10 samples
    for i in range(10):
        t = now + i * 0.1
        sample = SensorSample(
            timestamp_s=t,
            ms=int(i * 100),
            ir=18000,
            red=17500,
            analog_ppg_raw=2200.0,
            ax_g=0.04,
            ay_g=0.08,
            az_g=0.99,
            gx_dps=1.2,
            gy_dps=0.8,
            gz_dps=0.5,
            temp_c=33.8,
            gsr_raw=1450,
            lux=15.0,
            room_temp_c=22.0,
            humidity_pct=48.0,
            pressure_hpa=1014.0,
            status=0,
        )
        ext.add_sample(sample)

    fv = ext.compute()

    # Verify MPU6050 features
    assert fv.motion_index >= 0.0
    assert hasattr(fv, "restlessness_score")
    assert hasattr(fv, "posture_tilt_deg")

    # Verify BME280 features
    assert fv.room_temp_c == 22.0
    assert fv.humidity_pct == 48.0
    assert fv.pressure_hpa == 1014.0
    assert fv.thermal_gradient_c is not None
    assert round(fv.thermal_gradient_c, 1) == round(33.8 - 22.0, 1)
    assert fv.apparent_temp_c is not None
    assert fv.environmental_comfort_score >= 80.0

    # Verify BH1750 features
    assert fv.lux == 15.0
    assert hasattr(fv, "night_light_exposure_score")

    # Shared features
    shared_ext = SharedFeatureExtractor()
    shared = shared_ext.extract(fv)
    assert shared.ambient_lux == 15.0
    assert shared.room_temp_c == 22.0
    assert shared.thermal_gradient_c is not None
    assert shared.provenance["room_temp_c"] == "MEASURED"
    assert shared.provenance["ambient_lux"] == "MEASURED"
    assert shared.provenance["motion_index"] == "MEASURED"
    assert shared.provenance["thermal_gradient_c"] == "DERIVED"
    assert shared.sensor_quality["bme280"] == 1.0
    assert shared.sensor_quality["bh1750"] == 1.0
    assert shared.sensor_quality["mpu6050"] == 1.0


def test_disease_modules_with_environmental_and_motion_telemetry():
    """Verify SleepModule and AutonomicModule evaluate environmental microclimate and actigraphy."""
    shared_ext = SharedFeatureExtractor()
    ext = RealtimeFeatureExtractor()

    sample = SensorSample(
        timestamp_s=time.time(),
        ms=1000,
        ir=18000,
        red=17500,
        analog_ppg_raw=2200.0,
        ax_g=0.02,
        ay_g=0.03,
        az_g=0.99,
        gx_dps=0.1,
        gy_dps=0.1,
        gz_dps=0.1,
        temp_c=34.2,
        gsr_raw=1200,
        lux=8.0,
        room_temp_c=21.0,
        humidity_pct=50.0,
        pressure_hpa=1013.25,
        status=0,
    )
    for _ in range(5):
        ext.add_sample(sample)

    fv = ext.compute()
    shared = shared_ext.extract(fv)

    # SleepModule test under normal conditions
    sleep_mod = SleepModule()
    sleep_res = sleep_mod.predict(shared)
    assert sleep_res.signal is not None
    assert "environmental_comfort_score" in sleep_res.extra
    assert "thermal_gradient_c" in sleep_res.extra
    assert sleep_res.extra["environmental_comfort_score"] >= 80.0

    # AutonomicModule test under normal conditions
    auto_mod = AutonomicModule()
    auto_res = auto_mod.predict(shared)
    assert auto_res.signal is not None
    assert "apparent_temp_c" in auto_res.extra
    assert "thermal_gradient_c" in auto_res.extra

    # Test under environmental strain (high nocturnal light & hot/humid room)
    strained_shared = shared_ext.extract(fv)
    strained_shared.night_light_exposure_score = 85.0
    strained_shared.ambient_lux = 180.0
    strained_shared.environmental_comfort_score = 25.0
    strained_shared.room_temp_c = 34.0
    strained_shared.barometric_strain_score = 65.0

    strained_sleep = sleep_mod.predict(strained_shared)
    assert any(d["domain"] in ("light_hygiene", "bedroom_microclimate") for d in strained_sleep.drivers)

    strained_auto = auto_mod.predict(strained_shared)
    assert any(d["domain"] == "environmental_strain" for d in strained_auto.drivers)
