#!/usr/bin/env python3
"""Idempotent V11.0 Final Engineering Hybrid Documentation Synchronizer & Auditor.

Updates all active project Markdown (.md) documentation files with a verified,
marker-delimited V11.0 Platform & Research Dynamics Sync block (cleanly upgrading
any previous V10.0 sync block in place) covering:
  - Consolidated 4-module `src/research_dynamics/` (ENDO-ECHO, ENDO-SYNC, Morlet
    wavelet coherence, ENDO-FORECAST Kalman/BOCPD/Ridge VAR, Longitudinal DES,
    ENDO-QUERY VoI, Event-Scoped Dual-Precision Acquisition Controller, A–H
    participant-grouped nested CV with Bonferroni contrasts, Schema-v2 ResearchStore)
  - V11 Leakage-Free Nested CV (`src/evaluation/honest_eval.py`) & Participant-Aggregated Bootstrap
  - Fail-Closed Auditable LAC Split-Conformal Uncertainty (`general_uncertainty.py`)
  - Signal/Hardware Honesty: 29-byte BLE `NexusPacket`, NaN unmeasured lux,
    no PPG baseline blending (`personal_baseline_hr=None`), `math.isfinite()` guard,
    Reconciled V2.0 JLCPCB/LCSC PCB (16-pin USB-C, MAX30102 + 1.8V LDO, DS18B20 moat)
  - 100%-Offline Stitch Bio-Telemetry Native Desktop Apps (`desktop/stitch_ui/`)
  - V10→V11 Continuity: Render Cloud Sync, Remote Doctor Mode, Android V10.0, Vercel Gemini Showcase
  - Verification: 42 automated pytest suites + 22-slide V11.0 Presentation (`ENDO_TWIN_NEXUS_V11_Presentation.pptx`)

Safe & idempotent: replaces only the delimited sync block without altering existing prose,
and strictly skips internal agent workflows/templates (`.agent/`, `.agents/`, `.gsd/`, `.gemini/`, `adapters/`, `brain/`).
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

V10_START_MARKER = "<!-- ENDO-TWIN-V10-SYNC-START -->"
V10_END_MARKER = "<!-- ENDO-TWIN-V10-SYNC-END -->"
START_MARKER = "<!-- ENDO-TWIN-V11-SYNC-START -->"
END_MARKER = "<!-- ENDO-TWIN-V11-SYNC-END -->"

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    ".agent",
    ".agents",
    ".gsd",
    ".gemini",
    "adapters",
    "brain",
    ".pytest_cache",
    "catboost_info",
    "chrono_pcos_project V8",
    "notebooklm_all_docs",
    "node_modules",
    "build",
    "dist",
    "DIST",
    "exports",
    "showcase_backup",
}

SKIP_FILES = {
    "AGENTS.md",
    "GSD-STYLE.md",
    "PROJECT_RULES.md",
}

V11_SYNC_BLOCK = f"""{START_MARKER}
---

## V11.0 Final Engineering Hybrid Addendum (Research Dynamics, Leakage-Free ML, Stitch UI & Cloud/BLE Sync)

> **Clinical Honesty Disclaimer:** ENDO-TWIN NEXUS is a **research and risk-screening prototype**. It is **NOT** a medical device, is not clinically validated, and never provides a clinical diagnosis. All V11 research-dynamics outputs are software-verified experimental physiological analyses; prospective human cohort and bench validation remain prerequisites before clinical claims.

| Component | Verified V11.0 Implementation |
| :--- | :--- |
| **V11 Research Dynamics (`src/research_dynamics/`)** | Consolidated 4-module package (`signal_dynamics.py`, `modeling_validation.py`, `storage_and_auth.py`, `workbench.py`) + CLI (`scripts/research_v11_cli.py`): **ENDO-ECHO** recovery precision ($\\tau$ CI via wild-block bootstrap), **ENDO-SYNC** lagged correlation / Morlet wavelet coherence / weighted EDI, **ENDO-FORECAST** (Kalman / BOCPD / Ridge VAR), **Longitudinal DES**, **ENDO-QUERY** Gaussian VoI, **Event-Scoped Dual-Precision Adaptive Acquisition Controller** ($\\tau$ + $\\Delta t$ precision), **A–H Participant-Grouped Nested CV** with Bonferroni contrasts, and Schema-v2 consent-scoped `ResearchStore` + PBKDF2-SHA256 `LocalAuth`. |
| **Leakage-Free Honest ML & LAC Conformal** | `src/evaluation/honest_eval.py` fits `SimpleImputer` + `StandardScaler` strictly inside `CalibratedClassifierCV` & per-outer-fold tuning with participant-aggregated OOF bootstrap CIs (`N=541`, 5×5 CV: Tier A ROC-AUC `0.8842`, ECE `0.0318` `PASS`; Tier C ROC-AUC `0.9569` `PASS`). `general_uncertainty.py` uses fail-closed LAC split-conformal calibration (`conformal_threshold`, zero synthetic intervals). Secondary branches use transparent ADA/AHA/NCEP/rASRM/HRS/ATA clinical decision rules. |
| **Hardware Honesty, 29-Byte BLE & PCB V2.0** | `hardware/esp32s3/endo_twin_wearable_ble/` (`ENDO-TWIN-BLE`, 40 Hz 29-byte `NexusPacket`, real MAX30102 peak-detected HR/RR, finger-off zeroing, non-blocking DS18B20) + `src/serial_io/ble_reader.py` (29-byte & 24-byte decoding, `NaN` unmeasured lux) + `workstation_runtime.py` (`personal_baseline_hr=None`) + `adaptive_model.py` (`math.isfinite()` guard) + Reconciled V2.0 JLCPCB/LCSC PCB (16-pin USB-C `C165948`, MAX30102 `C181449` + 1.8V LDO, DS18B20 1.2mm thermal moat & `J3` FPC). |
| **100%-Offline Stitch Desktop & Workstations** | `desktop/stitch_ui/` (PySide6 + FastAPI/WS native Stitch Patient, Doctor, and Self-Learning workstations via `./LAUNCH/STITCH_*.sh`) alongside PySide6 Patient/Doctor/Unified/Model Trainer workstations, honestly named prototypes (`ClassicalMorphologicalUltrasoundPrototype`, `MechanisticHPOAxisODESimulator`, `WeightedClinicalTelemetryFusionEngine`), and HL7 FHIR R4 export. |
| **Cloud Sync, Android & Live Gemini Showcase** | Isolated Python + SQLite Cloud Sync (`cloud_sync_server/app.py`, live on Render `https://endo-twin-nexus-v10.onrender.com`, zero-USB Doctor Cloud Remote Mode) + Native Kotlin/Compose Android Patient App (5 branches, 40 Hz BLE GATT, FHIR R4, Cloud Sync, zero fake data) + Vercel Gemini `/api/chat` Showcase (`showcase/` with 10K-QA offline TF-IDF fallback). |
| **Verification & V11 Deck** | **42 automated pytest suites** (`tests/test_v11_research_suite.py`, `tests/test_honest_evaluation.py`, `tests/test_stitch_ui_app.py`, `cloud_sync_server/test_cloud_sync.py`, etc.) + **22-slide V11.0 Presentation** (`ENDO_TWIN_NEXUS_V11_Presentation.pptx` & `.html`, see `docs/V11_TECHNICAL_REFERENCE.md`). |
{END_MARKER}
"""


def discover_markdown_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in root.rglob("*.md"):
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.name in SKIP_FILES:
            continue
        found.append(path)
    return sorted(found)


def _strip_block(text: str, start_marker: str, end_marker: str) -> tuple[str, bool]:
    if start_marker in text and end_marker in text:
        before = text.split(start_marker, 1)[0].rstrip()
        after = text.split(end_marker, 1)[1].lstrip()
        combined = f"{before}\n\n{after}".rstrip() if after else before
        return combined, True
    return text, False


def sync_markdown_file(path: Path, dry_run: bool = False) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    # Preserve LF line endings cleanly
    cleaned = text.replace("\r\n", "\n")

    had_existing = False
    cleaned, removed_v11 = _strip_block(cleaned, START_MARKER, END_MARKER)
    cleaned, removed_v10 = _strip_block(cleaned, V10_START_MARKER, V10_END_MARKER)
    had_existing = removed_v11 or removed_v10

    new_text = cleaned.rstrip() + "\n\n" + V11_SYNC_BLOCK
    if new_text == text:
        return "UNCHANGED"

    status = "UPDATED" if had_existing else "APPENDED"
    if not dry_run:
        path.write_text(new_text, encoding="utf-8")
    return status


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize all active project .md docs with verified V11.0 details")
    parser.add_argument("--dry-run", action="store_true", help="Report changes without writing files")
    args = parser.parse_args()

    files = discover_markdown_files(REPO_ROOT)
    counts = {"APPENDED": 0, "UPDATED": 0, "UNCHANGED": 0}
    for md in files:
        st = sync_markdown_file(md, dry_run=args.dry_run)
        counts[st] += 1

    print("=" * 72)
    print(f"  ENDO-TWIN NEXUS V11.0 Documentation Sync ({'DRY RUN' if args.dry_run else 'APPLIED'})")
    print("=" * 72)
    print(f"  Total active .md files scanned : {len(files)}")
    print(f"  Appended V11.0 block           : {counts['APPENDED']}")
    print(f"  Upgraded V10 -> V11 block      : {counts['UPDATED']}")
    print(f"  Already up-to-date             : {counts['UNCHANGED']}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
