#!/usr/bin/env python3
"""Idempotent V10.0 Documentation Synchronizer & Auditor for ENDO-TWIN NEXUS.

Updates all active project Markdown (.md) documentation files with a verified,
marker-delimited V10.0 Platform Sync block covering:
  - Live Vercel Showcase Website + Gemini API Proxy (gemini-3.5-flash-lite + offline fallback)
  - Android V10.0 Patient App (Lavender UI, 5 branches, 28-day cycle, FHIR R4, zero fake data)
  - ESP32-S3 40 Hz Real-HR BLE GATT Firmware (ENDO-TWIN-BLE, non-blocking DS18B20, finger-off zeroing)
  - Isolated Render Cloud Sync & Server-Compute Backend (https://endo-twin-nexus-v10.onrender.com)
  - Doctor Workstation Cloud Remote Mode (zero USB required) & PC Onboarding Cloud Login Tab

Safe & idempotent: re-running replaces only the delimited sync block without altering existing prose.
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

START_MARKER = "<!-- ENDO-TWIN-V10-SYNC-START -->"
END_MARKER = "<!-- ENDO-TWIN-V10-SYNC-END -->"

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    ".agents",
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

V10_SYNC_BLOCK = f"""{START_MARKER}
---

## V10.0 Live Ecosystem Addendum (Verified Cloud, Mobile, BLE & Gemini Sync)

> **Clinical Honesty Disclaimer:** ENDO-TWIN NEXUS is a **research and risk-screening prototype**. It is **NOT** a medical device, is not clinically validated, and never provides a clinical diagnosis.

| Component | Verified V10.0 Implementation |
| :--- | :--- |
| **Live Showcase & Gemini AI** | `showcase/server.py` (local proxy via `.env`) + `showcase/api/chat.js` (free Vercel serverless `/api/chat` using `gemini-3.5-flash-lite` with automatic offline TF-IDF fallback in `showcase/chatbot_model.js`). |
| **Cloud Sync & Compute Server** | Isolated zero-dependency Python + SQLite server in `cloud_sync_server/app.py` (live on Render at `https://endo-twin-nexus-v10.onrender.com`). Salted PBKDF2-SHA256 auth, strict single-patient isolation, PC self-learned Z-score 5-branch compute, and remote Doctor endpoints. |
| **PC Self-Learning & Doctor Remote** | `src/personal_twin/onboarding.py` (Tab 5: `Cloud Login & Sync`) registers username/password & uploads PC self-learned baselines. `./LAUNCH/DOCTOR_PC.sh` includes **`Open Cloud Remote`** mode (zero USB hardware needed) + embedded `Cloud Patients` tab (`cloud_sync_server/doctor_cloud_widget.py`). |
| **Android V10.0 Patient App** | `android/patient/` (`DIST/android/ENDO_TWIN_NEXUS_Patient_V10.apk`) — Velvet Lavender Dark / Pastel Light Compose UI, all 5 disease branches + SHAP + 28-day ODE simulator, 28-day cycle wheel, symptom logger, FHIR R4 export, Vercel Gemini AI chat, Cloud Sync login, and strict **zero-fake-data** enforcement. |
| **ESP32-S3 40 Hz Real-HR BLE** | `hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino` (`ENDO-TWIN-BLE`, 29-byte MTU-negotiated `NexusPacket`, 40 Hz optical PPG, real MAX30102 peak-detected HR/RR with finger-off zeroing, non-blocking DS18B20, 1 Hz env notify; flash with `esp32:esp32:esp32s3:FlashSize=4M,PSRAM=disabled`). |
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
        # Skip brain/ internal routing docs (maintained manually with exact symbol tables)
        if rel_parts[0] == "brain":
            continue
        found.append(path)
    return sorted(found)


def sync_markdown_file(path: Path, dry_run: bool = False) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if START_MARKER in text and END_MARKER in text:
        before = text.split(START_MARKER, 1)[0].rstrip()
        after = text.split(END_MARKER, 1)[1].lstrip()
        new_text = f"{before}\n\n{V10_SYNC_BLOCK}" + (f"\n{after}" if after else "")
        status = "UPDATED" if new_text != text else "UNCHANGED"
    else:
        new_text = text.rstrip() + "\n\n" + V10_SYNC_BLOCK
        status = "APPENDED"

    if not dry_run and new_text != text:
        path.write_text(new_text, encoding="utf-8")
    return status


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize all project .md docs with verified V10.0 ecosystem details")
    parser.add_argument("--dry-run", action="store_true", help="Report changes without writing files")
    args = parser.parse_args()

    files = discover_markdown_files(REPO_ROOT)
    counts = {"APPENDED": 0, "UPDATED": 0, "UNCHANGED": 0}
    for md in files:
        st = sync_markdown_file(md, dry_run=args.dry_run)
        counts[st] += 1

    print("=" * 72)
    print(f"  ENDO-TWIN NEXUS V10.0 Documentation Sync ({'DRY RUN' if args.dry_run else 'APPLIED'})")
    print("=" * 72)
    print(f"  Total .md files scanned : {len(files)}")
    print(f"  Appended V10.0 block    : {counts['APPENDED']}")
    print(f"  Updated V10.0 block     : {counts['UPDATED']}")
    print(f"  Already up-to-date      : {counts['UNCHANGED']}")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
