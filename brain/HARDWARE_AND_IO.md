# Hardware Firmware, Serial/BLE/TCP I/O & Signal Processing

> Consult this file for ESP32-S3/Arduino firmware, PCB files, packet parsing, telemetry readers, bridge server, and physiological signal processing.

---

## 1. Active Firmware & PCB (`hardware/`)

| Path | Target | Notes |
| :--- | :--- | :--- |
| `hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino` | **ESP32-S3 Wearable (Primary)** | USB Serial + Wi-Fi TCP `$CP3` CRC telemetry. Pinout: Analog PPG `GPIO4`, GSR `GPIO5`, DS18B20 `GPIO6`, MPU6050 I2C |
| `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino` | **ESP32-S3 BLE Wearable** | BLE GATT wireless telemetry |
| `hardware/arduino/endo_twin_mega_lab/endo_twin_mega_lab.ino` | Arduino Mega Lab | Multi-sensor bench/lab hub |
| `hardware/arduino/chrono_pcos_mega_firmware/chrono_pcos_mega_firmware.ino` | Arduino Mega (V8.3) | Classic Mega hub firmware |
| `hardware/esp8266/endo_twin_sensor_pod/endo_twin_sensor_pod.ino` | ESP8266 Sensor Pod | Compact Wi-Fi sensor pod |
| `hardware/pcb/` | PCB Fabrication | `BOM_LCSC_JLCPCB.csv`, `CIRCUIT_NETLIST.net`, `SCHEMATIC_DESIGN_GUIDE.md`, `ENCLOSURE_3D_PRINTING_SPECS.md`, `ENDO_TWIN_NEXUS_PCB_GERBERS.zip` |
| `hardware/legacy/` | Archived | Legacy Mega V8, Nano pod, ESP32, ESP8266 bridge (**do not edit unless asked**) |

---

## 2. Telemetry Readers, Packet Protocol & Bridge (`src/serial_io/` & `services/`)

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/serial_io/packet_parser.py` | 254 | `PPGCalibrationEvent`, `PacketParseError`, `PacketParser`, `xor_crc_ascii`, `decode_status_flags` | Parses `$CP2` / `$CP3` CRC-checked telemetry packets |
| `src/serial_io/arduino_reader.py` | 150 | `ArduinoReader` | Threaded PySerial reader with auto-reconnect & stale detection |
| `src/serial_io/network_reader.py` | 141 | `NetworkReader` | TCP network reader for ESP32-S3 Wi-Fi wearable |
| `src/serial_io/ble_reader.py` | 196 | `NexusBLETelemetry`, `BLEReader`, `unpack_nexus_packet`, `telemetry_to_sensor_sample` | BLE GATT wireless reader |
| `src/serial_io/led_controller.py` | 35 | `LEDController` | LED / buzzer command helper |
| `services/bridge/server.py` | 68 | `EndoTwinBridgeServer` | Local-LAN phone ↔ workstation bridge |
| `core/sensors/sensor_manager.py` | 253 | `SensorDescriptor`, `ModularSensorManager` | Modular sensor discovery & management |

---

## 3. Signal Processing, Calibration & Feature Extraction

### Streaming Signal Processors (`src/signal_processing/`)
| File | Lines | Key Classes / Functions | Signal |
| :--- | :---: | :--- | :--- |
| `src/signal_processing/ppg.py` | 251 | `PPGProcessor` | Optical PPG filtering, peak detection, HR & quality-gated HRV |
| `src/signal_processing/analog_ppg.py` | 211 | `AnalogPPGProcessor` | Single-channel analog pulse-sensor processing |
| `src/signal_processing/hrv.py` | 53 | `HRVBuffer`, `clean_ibi_seconds`, `hrv_time_domain` | RMSSD / SDNN HRV extraction |
| `src/signal_processing/ecg.py` | 82 | `ECGProcessor` | AD8232 analog ECG processing |
| `src/signal_processing/gsr.py` | 60 | `GSRProcessor` | GSR / EDA sympathetic arousal features |
| `src/signal_processing/imu.py` | 117 | `IMUProcessor` | MPU6050 6-DoF motion, activity & posture |
| `src/signal_processing/temperature.py` | 63 | `TemperatureProcessor` | DS18B20 skin temperature trends |
| `src/signal_processing/spo2.py` | 35 | `estimate_spo2` | Educational SpO2 from red/IR PPG |
| `src/signal_processing/environment.py` | 340 | `EnvironmentalProcessor` | BME280 & BH1750 environmental telemetry |
| `src/signal_processing/filters.py` | 64 | `MovingAverage`, `ExponentialSmoother`, `DCBlocker`, `robust_detrend`, `rolling_rms` | SciPy-free streaming DSP filters |

### Calibration, Quality Control & Feature Extraction (`src/core/` & `src/utils/`)
| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/core/raw_calibration.py` | 256 | `ChannelCalibration`, `RawAutoCalibrator` | Automatic raw-sensor calibration |
| `src/core/quality_control.py` | 232 | `QualityThresholds`, `SensorQualityControl` | Signal quality gating & dropout detection |
| `src/core/feature_extraction.py` | 366 | `RealtimeFeatureExtractor` | Converts raw sensor windows to `FeatureVector` |
| `src/core/shared_features.py` | 179 | `SharedFeatureExtractor` | Builds `SharedPhysiologicalFeatures` across modules |
| `src/utils/quality.py` | 270 | `ppg_window_features`, `ppg_quality`, `completeness_score` | Signal quality scoring helpers |
| `src/utils/replay.py` | 85 | `FeatureReplay`, `features_from_frame` | Physiological signal replay |
| `src/utils/demo_stream.py` | 104 | `DemoSensorStream` | Synthetic live stream for UI demo only (must be labeled as demo!) |
