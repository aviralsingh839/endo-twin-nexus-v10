"""
Multi-channel logging subsystem for ENDO-TWIN NEXUS.
Manages dedicated log files in logs/ for:
- application.log
- sensor.log
- serial.log
- model.log
- database.log
"""
from __future__ import annotations

import logging
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = ROOT / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

_FORMATTER = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")


def _get_channel_logger(name: str, filename: str, level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not any(isinstance(h, logging.FileHandler) for h in logger.handlers):
        log_path = LOGS_DIR / filename
        fh = logging.FileHandler(str(log_path), encoding="utf-8")
        fh.setFormatter(_FORMATTER)
        logger.addHandler(fh)

        # Stream handler for console
        if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
            sh = logging.StreamHandler()
            sh.setFormatter(_FORMATTER)
            logger.addHandler(sh)
    return logger


def get_app_logger() -> logging.Logger:
    return _get_channel_logger("endo_twin.app", "application.log")


def get_sensor_logger() -> logging.Logger:
    return _get_channel_logger("endo_twin.sensor", "sensor.log")


def get_serial_logger() -> logging.Logger:
    return _get_channel_logger("endo_twin.serial", "serial.log")


def get_model_logger() -> logging.Logger:
    return _get_channel_logger("endo_twin.model", "model.log")


def get_database_logger() -> logging.Logger:
    return _get_channel_logger("endo_twin.database", "database.log")


def setup_logging(log_file: str | Path | None = None) -> logging.Logger:
    """Backward compatibility with existing calls."""
    if log_file:
        return _get_channel_logger("endo_twin", Path(log_file).name)
    return get_app_logger()
