"""Unit tests for ModularSensorManager."""

from core.sensors.sensor_manager import ModularSensorManager
from types import SimpleNamespace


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
