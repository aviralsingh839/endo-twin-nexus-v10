#!/usr/bin/env bash
# Launch ENDO-TWIN NEXUS — Exact Stitch Doctor Clinical Workstation (100% Offline + Cloud Sync)
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"
export PYTHONPATH="$DIR:$DIR/src${PYTHONPATH:+:$PYTHONPATH}"
exec .venv/bin/python desktop/stitch_ui/app.py --role doctor "$@"
