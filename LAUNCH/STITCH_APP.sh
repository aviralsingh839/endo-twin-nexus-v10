#!/usr/bin/env bash
# Launch ENDO-TWIN NEXUS — Exact Stitch Bio-Telemetry Native Desktop App (Live ESP32-S3 Hardware)
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"
export PYTHONPATH="$DIR:$DIR/src${PYTHONPATH:+:$PYTHONPATH}"
exec .venv/bin/python desktop/stitch_ui/app.py "$@"
