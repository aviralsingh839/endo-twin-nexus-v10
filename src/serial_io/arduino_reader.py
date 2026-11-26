"""Threaded PySerial reader for Arduino packets with auto-reconnect."""
from __future__ import annotations
import threading, time
from typing import Optional
try:
    import serial
    from serial.tools import list_ports
except Exception:
    serial = None
    list_ports = None
from PySide6.QtCore import QObject, Signal
from src.config import RECONNECT_RETRY_S, SERIAL_BAUD, SERIAL_TIMEOUT_S, STALE_DATA_TIMEOUT_S
from src.data_models import SensorSample
from src.serial_io.packet_parser import PacketParseError, PacketParser

class _SerialStaleError(Exception):
    """Raised when no data arrives for longer than the stale timeout."""

class ArduinoReader(QObject):
    sample_received=Signal(object)
    calibration_received=Signal(object)
    error_received=Signal(str)
    state_changed=Signal(str)
    def __init__(self,port:str,baud:int=SERIAL_BAUD,require_crc:bool=True,parent=None):
        super().__init__(parent); self.port=port; self.baud=baud; self.require_crc=require_crc
        self._thread:Optional[threading.Thread]=None; self._stop=threading.Event(); self._serial=None
        self.parser=PacketParser(require_crc=require_crc)
        self._latest_sample: Optional[SensorSample] = None
        self._sample_seq = 0
        self._consumed_seq = 0
        self._sample_lock = threading.Lock()
    @staticmethod
    def available_ports()->list[str]:
        if list_ports is None:
            return []
        import re
        valid_ports: list[str] = []
        for p in list_ports.comports():
            dev = p.device
            # Exclude standard Linux motherboard dummy UART ports (/dev/ttyS0 - /dev/ttyS99)
            if re.match(r"^/dev/ttyS\d+$", dev):
                continue
            # Accept USB-serial, ACM, rfcomm (BLE/Bluetooth serial), macOS USB, and Windows COM
            if any(prefix in dev for prefix in ("/ttyACM", "/ttyUSB", "/ttyrfcomm", "/rfcomm", "cu.usb", "tty.usb", "cu.SLAB", "cu.wch")) or dev.upper().startswith("COM"):
                valid_ports.append(dev)
            elif p.hwid and p.hwid != "n/a" and any(k in p.hwid.upper() for k in ("USB", "VID:", "PID:")):
                valid_ports.append(dev)
        return valid_ports
    def start(self):
        if self._thread and self._thread.is_alive(): return
        with self._sample_lock:
            self._latest_sample = None
            self._sample_seq = 0
            self._consumed_seq = 0
        self._stop.clear(); self._thread=threading.Thread(target=self._run,daemon=True); self._thread.start()
    def stop(self):
        self._stop.set()
        if self._serial is not None:
            try:self._serial.close()
            except Exception:pass
        self.state_changed.emit("stopped")
    def has_sample(self) -> bool:
        with self._sample_lock:
            return self._sample_seq > self._consumed_seq

    def get_sample(self) -> Optional[SensorSample]:
        with self._sample_lock:
            sample = self._latest_sample
            self._consumed_seq = self._sample_seq
            return sample

    def write_command(self,command:str):
        if self._serial is None:return
        if not command.endswith("\n"):command+="\n"
        try:self._serial.write(command.encode("ascii",errors="ignore")); self._serial.flush()
        except Exception as exc:self.error_received.emit(f"Serial write failed: {exc}")
    def _safe_emit(self, signal, *args):
        try:
            if not self._stop.is_set():
                signal.emit(*args)
        except (RuntimeError, Exception):
            pass

    def _run(self):
        if serial is None:
            self._safe_emit(self.error_received, "pyserial is not installed")
            return
        import re
        while not self._stop.is_set():
            active_port = self.port
            # Disregard dummy motherboard UART ports (/dev/ttyS*)
            if active_port and re.match(r"^/dev/ttyS\d+$", active_port):
                active_port = ""
            if not active_port:
                ports = self.available_ports()
                active_port = ports[0] if ports else ""

            if not active_port:
                self._safe_emit(self.state_changed, "disconnected:no_hardware")
                deadline = time.time() + min(float(RECONNECT_RETRY_S), 1.5)
                while time.time() < deadline and not self._stop.is_set():
                    time.sleep(0.3)
                continue

            try:
                self._serial=serial.Serial(active_port,self.baud,timeout=min(float(SERIAL_TIMEOUT_S),0.05),write_timeout=0.20)
                time.sleep(0.55)
                self._safe_emit(self.state_changed, f"connected:{active_port}")
                self._read_loop()
            except _SerialStaleError:
                self._safe_emit(self.error_received, f"Serial link to {active_port} went silent; reconnecting...")
            except Exception as exc:
                self._safe_emit(self.error_received, f"Serial connection problem on {active_port}: {exc}")
            finally:
                try:
                    if self._serial is not None:self._serial.close()
                except Exception:pass
                self._serial=None
            if self._stop.is_set():break
            self._safe_emit(self.state_changed, "reconnecting")
            deadline=time.time()+RECONNECT_RETRY_S
            while time.time()<deadline and not self._stop.is_set():time.sleep(0.1)
        self._safe_emit(self.state_changed, "stopped")
    def _read_loop(self):
        assert self._serial is not None
        last_data=time.time()
        while not self._stop.is_set():
            try:
                line=self._serial.readline().decode("ascii",errors="replace").strip()
                if not line:
                    if time.time()-last_data>STALE_DATA_TIMEOUT_S: raise _SerialStaleError()
                    continue
                last_data=time.time()
                # Firmware diagnostics, boot logs, and ACKs are human-readable and are not data packets.
                if not line.startswith("$") or line.startswith("$ACK,"):
                    continue
                if line.startswith("$PCAL,"):
                    self.calibration_received.emit(self.parser.parse_calibration_event(line))
                    continue
                if not (line.startswith("$CP3,") or line.startswith("$CP2,") or line.startswith("$CP,")):
                    continue
                sample:SensorSample=self.parser.parse(line)
                with self._sample_lock:
                    self._latest_sample = sample
                    self._sample_seq += 1
                self.sample_received.emit(sample)
            except PacketParseError as exc:self.error_received.emit(f"Packet parse error: {exc}")
            except Exception as exc:
                if isinstance(exc,_SerialStaleError): raise
                self.error_received.emit(f"Serial read error: {exc}"); raise
