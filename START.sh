#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$ROOT/logs" "$ROOT/DIST/android" "$ROOT/data/bridge/inbox"
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
export ENDO_EXT="${ENDO_EXT:-1}"
VENV="$ROOT/.venv/bin/python"
need(){ [[ -x "$VENV" ]] || { echo "ERROR: .venv missing. Run ./setup_garuda.sh"; exit 1; }; }
runpy(){ need; "$VENV" "$@"; }

export QT_LOGGING_RULES="qt.qpa.wayland*=false;qt.qpa.xcb*=false"
export QT_QPA_PLATFORM="xcb;wayland"

menu(){
 while true; do
  clear 2>/dev/null || true
  cat <<'EOF'
========================================================================
ENDO-TWIN NEXUS V10.0 — BIO-TELEMETRY DIGITAL TWIN PLATFORM
100% Offline Desktop • ESP32-S3 Wearable • Cloud Sync • Android APKs
========================================================================
  STITCH BIO-TELEMETRY WORKSTATIONS (V10.0 NATIVE APPS):
   1) Patient Workstation — Stitch V10.0 (Live ESP32-S3 + Cloud Sync)
   2) Patient Workstation — Stitch V10.0 (Demo Simulation)
   3) Doctor Clinical Workstation — Stitch V10.0 (Live + Cloud Sync)
   4) Doctor Clinical Workstation — Stitch V10.0 (Demo Simulation)

  CLASSIC PYQT WORKSTATIONS & BRANCH COCKPITS:
   5) Doctor Workstation (Classic Multi-Branch Cockpit)
   6) Patient Workstation — PCOS & Reproductive-Endocrine Twin
   7) Patient Workstation — Endometriosis & Adenomyosis Twin
   8) Patient Workstation — Type 2 Diabetes & Cardiometabolic Twin
   9) Patient Workstation — POTS & Autonomic Dysregulation Twin
  10) Patient Workstation — Thyroid & Basal Metabolism Twin
  11) Unified Workstation + Wearable (Hardware Auto-Detect Hub)

  MOBILE APKS, LABS & PLATFORM TOOLS:
  12) Build & Install Android APKs (Patient & Doctor)
  13) Self-Learning Model Studio • Bayesian Patient Baselines
  14) Standalone AI Model Training Studio
  15) ENDO-TWIN Platform Main App
  16) Website / Interactive Project Showcase (V10.0)
  17) Run All Verification Tests (pytest)
  18) Project Health Diagnostics
  19) Developer Control Center
  20) Exit
========================================================================
EOF
  read -r -p "Select [1-20]: " choice || exit 0
  case "$choice" in
   1) echo "► Launching Stitch V10.0 Patient Workstation (Live Hardware + Cloud Sync)..."; bash "$ROOT/LAUNCH/STITCH_APP.sh" ;;
   2) echo "► Launching Stitch V10.0 Patient Workstation (Demo Simulation)..."; bash "$ROOT/LAUNCH/STITCH_APP_DEMO.sh" ;;
   3) echo "► Launching Stitch V10.0 Doctor Clinical Workstation (Live + Cloud Sync)..."; bash "$ROOT/LAUNCH/STITCH_DOCTOR.sh" ;;
   4) echo "► Launching Stitch V10.0 Doctor Clinical Workstation (Demo Simulation)..."; bash "$ROOT/LAUNCH/STITCH_DOCTOR_DEMO.sh" ;;
   5) echo "► Launching Classic Doctor Workstation..."; ( sleep 0.5; xdotool search --name "Doctor Desktop" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/doctor_app/main_enhanced.py" ;;
   6) echo "► Launching Patient Workstation — PCOS..."; runpy "$ROOT/desktop/patient_app/main.py" --branch pcos ;;
   7) echo "► Launching Patient Workstation — Endometriosis..."; runpy "$ROOT/desktop/patient_app/main.py" --branch endometriosis ;;
   8) echo "► Launching Patient Workstation — Type 2 Diabetes..."; runpy "$ROOT/desktop/patient_app/main.py" --branch diabetes ;;
   9) echo "► Launching Patient Workstation — POTS & Autonomic..."; runpy "$ROOT/desktop/patient_app/main.py" --branch autonomic_pots ;;
   10) echo "► Launching Patient Workstation — Thyroid..."; runpy "$ROOT/desktop/patient_app/main.py" --branch thyroid ;;
   11) echo "► Launching Unified Workstation..."; runpy "$ROOT/desktop/unified_workstation.py" ;;
   12) "$ROOT/build_apks.sh" menu ;;
   13) echo "► Launching Stitch V10.0 Self-Learning & Clinical Intake Studio..."; bash "$ROOT/LAUNCH/STITCH_SELF_LEARNING.sh" ;;
   14) echo "► Launching AI Model Training Studio..."; runpy "$ROOT/desktop/model_trainer_app.py" ;;
   15) echo "► Launching ENDO-TWIN Platform..."; runpy "$ROOT/apps/main/main_app.py" ;;
   16) echo "► Launching ENDO-TWIN NEXUS Interactive Showcase Website..."; bash "$ROOT/LAUNCH/SHOWCASE.sh" ;;
   17) need; "$VENV" -m pytest -q ;;
   18) "$ROOT/scripts/diagnostics/project_health.sh" ;;
   19) runpy "$ROOT/launcher/main.py" ;;
   20) exit 0 ;;
   *) echo "Invalid choice"; sleep 1 ;;
  esac
 done
}

MODE=""; [[ $# -ge 1 ]] && MODE="$1"
if [[ -z "$MODE" ]]; then
  menu
  exit 0
fi
shift || true
case "$MODE" in
 menu) menu ;;
 stitch|stitch-patient) bash "$ROOT/LAUNCH/STITCH_APP.sh" "$@" ;;
 stitch-demo|stitch-patient-demo) bash "$ROOT/LAUNCH/STITCH_APP_DEMO.sh" "$@" ;;
 stitch-doctor) bash "$ROOT/LAUNCH/STITCH_DOCTOR.sh" "$@" ;;
 stitch-doctor-demo) bash "$ROOT/LAUNCH/STITCH_DOCTOR_DEMO.sh" "$@" ;;
 self-learning|personal-twin|stitch-self-learning) bash "$ROOT/LAUNCH/STITCH_SELF_LEARNING.sh" "$@" ;;
 onboard|profile) runpy -m src.personal_twin.onboarding "$@" ;;
 unified|workstation) runpy "$ROOT/desktop/unified_workstation.py" "$@" ;;
 doctor|doctor-pc) runpy "$ROOT/desktop/doctor_app/main_enhanced.py" "$@" ;;
 patient-pcos|pcos) runpy "$ROOT/desktop/patient_app/main.py" --branch pcos "$@" ;;
 patient-endo|patient-endometriosis|endometriosis) runpy "$ROOT/desktop/patient_app/main.py" --branch endometriosis "$@" ;;
 patient-diabetes|patient-diab|diabetes|diab|t2d) runpy "$ROOT/desktop/patient_app/main.py" --branch diabetes "$@" ;;
 patient-pots|pots|autonomic) runpy "$ROOT/desktop/patient_app/main.py" --branch autonomic_pots "$@" ;;
 patient-thyroid|thyroid) runpy "$ROOT/desktop/patient_app/main.py" --branch thyroid "$@" ;;
 patient|patient-pc)
   BRANCH_ARG=""
   if [[ $# -ge 1 && ! "$1" =~ ^- ]]; then
     BRANCH_ARG="--branch $1"
     shift || true
   fi
   runpy "$ROOT/desktop/patient_app/main.py" $BRANCH_ARG "$@"
   ;;
 endo-twin|general|platform) runpy "$ROOT/apps/main/main_app.py" "$@" ;;
 website|web|site|showcase-web) bash "$ROOT/LAUNCH/SHOWCASE.sh" ;;
 website-legacy|portal-v86) bash "$ROOT/LAUNCH/WEBSITE.sh" ;;
 gui|control-center) runpy "$ROOT/launcher/main.py" ;;
 model-trainer|trainer) runpy "$ROOT/desktop/model_trainer_app.py" "$@" ;;
 build-apks|build) TARGET=""; [[ $# -ge 1 ]] && TARGET="$1"; [[ -n "$TARGET" ]] || TARGET=menu; "$ROOT/build_apks.sh" "$TARGET" ;;
 setup-android) "$ROOT/setup_android.sh" ;;
 setup) "$ROOT/setup_garuda.sh" ;;
 test|tests) need; "$VENV" -m pytest -q ;;
 test-cross) need; "$VENV" "$ROOT/tests/test_endo_twin_isolation.py"; [[ ! -f "$ROOT/tests/test_multi_patient_isolation.py" ]] || "$VENV" "$ROOT/tests/test_multi_patient_isolation.py" ;;
 health|project-health) "$ROOT/scripts/diagnostics/project_health.sh" ;;
 demo|showcase) runpy "$ROOT/demo/full_showcase.py" ;;
 research|lab) runpy -c 'from src.endo_twin.core.twin_core import EndoTwinCore; c=EndoTwinCore(); print("ENDO-TWIN",c.version)' ;;
 help|--help|-h)
   echo "Run ./START.sh for the interactive application list."
   echo "Direct CLI commands:"
   echo "  Stitch V10.0 Apps:    stitch-patient, stitch-patient-demo, stitch-doctor, stitch-doctor-demo"
   echo "  Classic Workstations: doctor, patient, patient-pcos, patient-endo, patient-diabetes, patient-pots, patient-thyroid"
   echo "  Mobile & Tools:       build-apks [patient|doctor|all], self-learning, unified, model-trainer, endo-twin, website, test, health, gui"
   ;;
 *) echo "Unknown command: $MODE"; exit 2 ;;
esac

