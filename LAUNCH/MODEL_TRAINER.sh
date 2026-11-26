#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
VENV="$ROOT/.venv/bin/python"
if [[ ! -x "$VENV" ]]; then
    VENV="python3"
fi

export QT_LOGGING_RULES="qt.qpa.wayland*=false;qt.qpa.xcb*=false"
export QT_QPA_PLATFORM="xcb;wayland"

echo "► Launching Standalone AI Model Training & Diagnostic Accuracy Studio..."
exec "$VENV" "$ROOT/desktop/model_trainer_app.py" "$@"
