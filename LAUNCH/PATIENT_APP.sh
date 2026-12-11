#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
VENV="$ROOT/.venv/bin/python"
if [[ ! -x "$VENV" ]]; then
    VENV="python3"
fi

export QT_LOGGING_RULES="qt.qpa.wayland*=false;qt.qpa.xcb*=false"
export QT_QPA_PLATFORM="xcb;wayland"

echo "► Launching Patient Workstation in Live Wearable Auto-Detect Mode..."
echo "  Connect ESP32-S3 wearable via Bluetooth LE (BLE), USB Serial, or Wi-Fi."
exec "$VENV" "$ROOT/desktop/patient_app/main.py" "$@"
