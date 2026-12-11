"""thermograd: ambient-compensated skin-temperature trend (DS18B20 skin + BMP280 ambient + MPU6050 motion).
No heat-flux sensor on current hardware, so compensation is a within-night ridge fit of skin vs ambient."""
from .thermal import assess, compensate, shift_logbf

__all__ = ["assess", "compensate", "shift_logbf"]
