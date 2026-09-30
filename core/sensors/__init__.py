"""Sensors wrappers and modular sensor manager for ENDO-TWIN NEXUS."""
import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from src.serial_io.packet_parser import PacketParser
    from src.serial_io.serial_manager import SerialManager
except ImportError:
    PacketParser = None
    SerialManager = None

from core.sensors.sensor_manager import ModularSensorManager, SensorDescriptor

__all__ = ['PacketParser', 'SerialManager', 'ModularSensorManager', 'SensorDescriptor']
