# Hardware Firmware, Serial/BLE/TCP I/O & Signal Processing

> Consult this file for ESP32-S3/Arduino firmware, PCB files, packet parsing, telemetry readers, bridge server, and physiological signal processing.

---

## 1. Active Firmware & PCB (`hardware/`)

| Path | Target | Notes |
| :--- | :--- | :--- |
| `hardware/esp32s3/endo_twin_wearable/endo_twin_wearable.ino` | **ESP32-S3 Wearable (Primary)** | USB Serial + Wi-Fi TCP `$CP3` CRC telemetry (40 Hz stream, direct 32-sample MAX30102 I2C FIFO drain at 50 Hz / 16384 nA + stall recovery + gentle auto-gain). Pinout: MAX30102 I2C `0x57` (`GPIO8`/`GPIO9`), optional GSR `GPIO5`, DS18B20 `GPIO6`, MPU6050/BME280/BH1750 I2C |
| `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino` | **ESP32-S3 BLE Wearable** | BLE GATT (`ENDO-TWIN-BLE`, 29-byte `NexusPacket` at 25 Hz zero-backlog stream with 4× full-res AC-centered PPG flag `0x10` & HR-lock flag `0x20`, direct 32-sample MAX30102 FIFO at 50 Hz / 16384 nA, 4th-order Butterworth HPF + 2nd-order LPF + 5 s Pearson autocorrelation & harmonic noise gate + parabolic refractory peaks, non-destructive LED auto-gain & instant finger-off zeroing, cached-ROM 11-bit DS18B20 ~2.5 Hz, BME280/BMP280; flash with `esp32:esp32:esp32s3:FlashSize=4M,PSRAM=disabled`) |
| `hardware/arduino/endo_twin_mega_lab/endo_twin_mega_lab.ino` | Arduino Mega Lab | Multi-sensor bench/lab hub |
| `hardware/arduino/chrono_pcos_mega_firmware/chrono_pcos_mega_firmware.ino` | Arduino Mega (V8.3) | Classic Mega hub firmware |
| `hardware/esp8266/endo_twin_sensor_pod/endo_twin_sensor_pod.ino` | ESP8266 Sensor Pod | Compact Wi-Fi sensor pod |
| `hardware/pcb/` | PCB Fabrication | Reconciled V2.0: 16-pin USB-C (`TYPE-C-31-M-12`, `C165948` + 5.1k CC1/CC2), MAX30102 (`C181449` + 1.8V LDO), DS18B20 1.2mm thermal moat & `J3` flex-tail FPC (`BOM_LCSC_JLCPCB.csv`, `CIRCUIT_NETLIST.net`, `SCHEMATIC_DESIGN_GUIDE.md`) |
| `hardware/pcb/smart_ring_kicad/` | **Clinical Smart Ring KiCad 10 PCB (V1.0)** | Minimal-cost single-sided (`F.Cu` only) `68.0 × 8.0 mm` 2-layer polyimide FPC (`endo_twin_ring.kicad_pro/.kicad_sch/.kicad_pcb`) + **JLCPCB Flex PCBA `82.0 × 79.0 mm` fixture carrier frame** (`endo_twin_ring_pcba_carrier.kicad_pcb`, strict `79 mm` fixture side, `>=70 mm` other side, `>=5 mm` rails on all 4 sides, 6× 1mm snip tabs, 4 tooling holes, 3 fiducials, all-positive origin), live in-stock LCSC parts (`NRF52832-QFAA-R` `C77540`, `MAX30101EFD+T` `C2859066`, `TMP117AIDRVR` `C699536`, `LIS2DH12TR` `C110926`, `MCP73832` `C38066` 15mA safe charger, `ME6211C18M5G-N` `C236671`, 2-MOSFET 1.8V-safe `VLED_SW` `AO3401A`+`AO3400A`, Yageo 2.4GHz `ANT3216LL00R2400A` `C293767`), 3-sided U-slot thermal moat, 4 via-free flex bend gaps, 45° hatched `B.Cu` GND plane, **0 DRC violations / 0 unconnected** (`jlcpcb/endo_twin_ring_PCBA_carrier_82x79mm_gerbers.zip`, `BOM_JLCPCB.csv`, `CPL_PCBA_carrier_JLCPCB.csv`, plus bare `endo_twin_ring_gerbers.zip`, `CPL_JLCPCB.csv`, and 3D renders). Generated via `scripts/generate_smart_ring_kicad.py` + FreeRouting v2.6.0. |
| `hardware/legacy/` | Archived | Legacy Mega V8, Nano pod, ESP32, ESP8266 bridge (**do not edit unless asked**) |

---

## 2. Telemetry Readers, Packet Protocol & Bridge (`src/serial_io/` & `services/`)

| File | Lines | Key Classes / Functions | Purpose |
| :--- | :---: | :--- | :--- |
| `src/serial_io/packet_parser.py` | 254 | `PPGCalibrationEvent`, `PacketParseError`, `PacketParser`, `xor_crc_ascii`, `decode_status_flags` | Parses `$CP2` / `$CP3` CRC-checked telemetry packets |
| `src/serial_io/arduino_reader.py` | 150 | `ArduinoReader` | Threaded PySerial reader with auto-reconnect & stale detection |
| `src/serial_io/network_reader.py` | 141 | `NetworkReader` | TCP network reader for ESP32-S3 Wi-Fi wearable |
| `src/serial_io/ble_reader.py` | 608 | `NexusBLETelemetry`, `BLEReader` (`scan_devices`, `parse_target`, `is_available`), `unpack_nexus_packet`, `unpack_standard_hr_packet`, `telemetry_to_sensor_sample` | Threaded `bleak`-backed PC BLE GATT client (Qt signals + polling API, 24-byte & V11 29-byte `NexusPacket` + SIG `0x2A37` HR fallback, auto-reconnect, NaN lux honesty) |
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
