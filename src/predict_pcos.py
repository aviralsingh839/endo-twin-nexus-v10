#!/usr/bin/env python3
"""Convenience CLI script for ENDO-TWIN NEXUS PCOS & Complication AI Prediction."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.disease_modules.pcos_ai_inference import main

if __name__ == "__main__":
    main()
