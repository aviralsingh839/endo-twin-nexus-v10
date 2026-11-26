#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p "$ROOT/logs" "$ROOT/DIST/android" "$ROOT/data/bridge/inbox"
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
ENDO-TWIN NEXUS V9.5 — MULTI-BRANCH PRECISION DIGITAL TWIN PLATFORM
Clinical Digital Twins • Real-Time Wearable • Multi-Disease Precision
========================================================================
  CLINICAL WORKSTATIONS:
  1) Doctor Workstation (Unified Multi-Branch Cockpit & Roster)
  2) Patient Workstation — PCOS & Reproductive-Endocrine Twin
  3) Patient Workstation — Endometriosis & Adenomyosis Twin
  4) Patient Workstation — Type 2 Diabetes & Cardiometabolic Twin
  5) Patient Workstation — POTS & Autonomic Dysregulation Twin
  6) Patient Workstation — Thyroid & Basal Metabolism Twin
  7) Patient Workstation — Interactive Branch Selector (Demo Mode)
  8) Patient Workstation — Interactive Branch Selector (Live Hardware)

  PLATFORM TOOLS & DIGITAL TWIN LABS:
  9) Unified Workstation + Wearable (Hardware Auto-Detect Hub)
 10) Self-Learning Model Studio • Bayesian Patient Baselines
 11) Standalone AI Model Training Studio
 12) ENDO-TWIN Platform Main App
 13) Website / Interactive Project Showcase (V10.0)
 14) Run All Verification Tests (pytest)
 15) Project Health Diagnostics
 16) Developer Control Center
 17) Exit
========================================================================
EOF
  read -r -p "Select [1-17]: " choice || exit 0
  case "$choice" in
   1) echo "► Launching Doctor Workstation (Unified Multi-Branch Cockpit)..."; ( sleep 0.5; xdotool search --name "Doctor Desktop" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/doctor_app/main_enhanced.py" ;;


   2) echo "► Launching Patient Workstation — PCOS & Reproductive-Endocrine..."; ( sleep 0.5; xdotool search --name "Patient Workstation" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --branch pcos ;;
   3) echo "► Launching Patient Workstation — Endometriosis & Adenomyosis..."; ( sleep 0.5; xdotool search --name "Patient Workstation" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --branch endometriosis ;;
   4) echo "► Launching Patient Workstation — Type 2 Diabetes & Cardiometabolic..."; ( sleep 0.5; xdotool search --name "Patient Workstation" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --branch diabetes ;;
   5) echo "► Launching Patient Workstation — POTS & Autonomic Dysregulation..."; ( sleep 0.5; xdotool search --name "Patient Workstation" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --branch autonomic_pots ;;
   6) echo "► Launching Patient Workstation — Thyroid & Basal Metabolism..."; ( sleep 0.5; xdotool search --name "Patient Workstation" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --branch thyroid ;;
   7) echo "► Launching Patient Workstation (Simulation Demo Mode)..."; ( sleep 0.5; xdotool search --name "Digital Hormone Twin" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" --demo ;;
   8) echo "► Launching Patient Workstation (Live Hardware Auto-Detect)..."; ( sleep 0.5; xdotool search --name "Digital Hormone Twin" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/patient_app/main.py" ;;
   9) echo "► Launching Unified Workstation..."; ( sleep 0.5; xdotool search --name "ENDO-TWIN NEXUS" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy "$ROOT/desktop/unified_workstation.py" ;;
   10) echo "► Launching Self-Learning App..."; ( sleep 0.5; xdotool search --name "Self-Learning" | tail -n 1 | xargs -r xdotool windowactivate 2>/dev/null || true ) & runpy -m src.personal_twin.self_learning_app ;;
   11) echo "► Launching AI Model Training Studio..."; runpy "$ROOT/desktop/model_trainer_app.py" ;;
   12) echo "► Launching ENDO-TWIN Platform..."; runpy "$ROOT/apps/main/main_app.py" ;;
   13) echo "► Launching ENDO-TWIN NEXUS Interactive Showcase Website..."; bash "$ROOT/LAUNCH/SHOWCASE.sh" ;;
   14) need; "$VENV" -m pytest -q ;;
   15) "$ROOT/scripts/diagnostics/project_health.sh" ;;
   16) runpy "$ROOT/launcher/main.py" ;;
   17) exit 0 ;;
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
 self-learning|personal-twin) runpy -m src.personal_twin.self_learning_app "$@" ;;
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
 build-apks|build) echo "Android build scripts retained; wearable-first workflow is desktop." ; TARGET=""; [[ $# -ge 2 ]] && TARGET="$2"; [[ -n "$TARGET" ]] || TARGET=menu; "$ROOT/build_apks.sh" "$TARGET" ;;
 setup-android) "$ROOT/setup_android.sh" ;;
 setup) "$ROOT/setup_garuda.sh" ;;
 test|tests) need; "$VENV" -m pytest -q ;;
 test-cross) need; "$VENV" "$ROOT/tests/test_endo_twin_isolation.py"; [[ ! -f "$ROOT/tests/test_multi_patient_isolation.py" ]] || "$VENV" "$ROOT/tests/test_multi_patient_isolation.py" ;;
 health|project-health) "$ROOT/scripts/diagnostics/project_health.sh" ;;
 demo|showcase) runpy "$ROOT/demo/full_showcase.py" ;;
 research|lab) runpy -c 'from src.endo_twin.core.twin_core import EndoTwinCore; c=EndoTwinCore(); print("ENDO-TWIN",c.version)' ;;
 help|--help|-h)
   echo "Run ./START.sh for the menu. ENDO-TWIN NEXUS with CHRONO-PCOS."
   echo "Multi-Branch Precision Digital Twin Platform (PCOS, Endometriosis, Diabetes, POTS, Thyroid)."
   echo "Self-learning collects patient details and person-specific baselines."
   echo "Direct CLI commands:"
   echo "  Patient Workstations: patient-pcos, patient-endo, patient-diabetes, patient-pots, patient-thyroid"
   echo "  Patient General:      patient, patient <branch> [--live|--demo]"
   echo "  Doctor Workstation:   doctor"
   echo "  Platform & Tools:     self-learning, unified, model-trainer, endo-twin, website (new showcase), website-legacy, test, health, gui."
   ;;
 *) echo "Unknown command: $MODE"; exit 2 ;;
esac

