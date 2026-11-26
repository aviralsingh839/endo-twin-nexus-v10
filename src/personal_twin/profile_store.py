"""Shared local, patient-scoped Personal Twin registry.

Schema v2:
- people[participant_id].profile
- people[participant_id].learning
- active_participant_id
The old single-profile schema is migrated automatically on read.
No cloud/network synchronization is performed.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from src.config import DATA_DIR

STATE_PATH = DATA_DIR / "personal_twin_state.json"
EVENTS_PATH = DATA_DIR / "personal_twin_events.jsonl"


def _empty_learning() -> dict[str, Any]:
    return {
        "version": "adaptive-personal-twin-v1",
        "samples": 0,
        "quality_weighted_samples": 0.0,
        "metrics": {},
        "hourly_profiles": {},
        "updated_at": None,
    }


def _default_state() -> dict[str, Any]:
    return {
        "schema_version": 2,
        "active_participant_id": None,
        "people": {},
        "profile": {},
        "learning": _empty_learning(),
        "created_at": None,
        "updated_at": None,
    }


def _migrate(data: dict[str, Any]) -> dict[str, Any]:
    base = _default_state()
    if not isinstance(data, dict):
        return base

    people = data.get("people")
    if isinstance(people, dict):
        base["people"] = people

    legacy_profile = data.get("profile")
    legacy_learning = data.get("learning")
    if not base["people"] and isinstance(legacy_profile, dict) and legacy_profile.get("participant_id"):
        pid = str(legacy_profile["participant_id"])
        base["people"][pid] = {
            "profile": dict(legacy_profile),
            "learning": dict(legacy_learning) if isinstance(legacy_learning, dict) else _empty_learning(),
        }

    active = data.get("active_participant_id")
    if active and str(active) in base["people"]:
        base["active_participant_id"] = str(active)
    elif base["people"]:
        base["active_participant_id"] = str(next(iter(base["people"])))
    elif isinstance(legacy_profile, dict) and legacy_profile.get("participant_id"):
        base["active_participant_id"] = str(legacy_profile["participant_id"])

    base["created_at"] = data.get("created_at")
    base["updated_at"] = data.get("updated_at")
    base["schema_version"] = 2
    _ensure_person_shape(base)
    _sync_aliases(base)
    return base


def _ensure_person_shape(state: dict[str, Any]) -> None:
    people = state.setdefault("people", {})
    for pid, record in list(people.items()):
        if not isinstance(record, dict):
            record = {}
            people[pid] = record
        profile = record.setdefault("profile", {})
        if not isinstance(profile, dict):
            record["profile"] = {}
        record.setdefault("learning", _empty_learning())
        if not isinstance(record["learning"], dict):
            record["learning"] = _empty_learning()


def _sync_aliases(state: dict[str, Any]) -> None:
    """Expose active profile/learning at top level for compatibility."""
    _ensure_person_shape(state)
    pid = state.get("active_participant_id")
    record = state["people"].get(str(pid)) if pid else None
    if record:
        state["profile"] = record["profile"]
        state["learning"] = record["learning"]
    else:
        state["profile"] = {}
        state["learning"] = _empty_learning()


def load_state() -> dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not STATE_PATH.exists():
        return _default_state()
    for attempt in range(4):
        try:
            content = STATE_PATH.read_text(encoding="utf-8")
            if not content.strip():
                if attempt < 3:
                    time.sleep(0.015)
                    continue
                return _default_state()
            data = json.loads(content)
            state = _migrate(data)
            return state
        except Exception:
            if attempt < 3:
                time.sleep(0.015)
                continue
            return _default_state()
    return _default_state()


DEFAULT_PATIENT_NAMES: dict[str, str] = {
    "LOCAL-PARTICIPANT": "Aviral",
    "DEMO-021": "Sarah Connor",
    "PT-9585FC42B3": "Sarah Connor",
    "PT-BBF3148377": "Sandeepa",
    "PT-4B25D4FE8B": "Ananya Patel",
    "PT-0F6A6CC3FC": "Priya Sharma",
    "PT-9BCF5DB4CD": "Rhea Kapoor",
    "PT-BCC27D7D3D": "Tara Sharma",
    "PT-BE3BD1FD6C": "Elena Rostova",
    "PT-F7E3BA5981": "Chloe Bennett",
    "PT-77F226DF23": "Maya Lin",
}


def resolve_patient_name(pid: str, prof: dict[str, Any] | None = None) -> str:
    prof = prof or {}
    raw = prof.get("alias") or prof.get("patient_name") or prof.get("display_name")
    if raw and not str(raw).startswith("PT-") and str(raw) != "LOCAL-PARTICIPANT":
        # Keep clean clean alias/name
        return str(raw).strip()
    if pid in DEFAULT_PATIENT_NAMES:
        return DEFAULT_PATIENT_NAMES[pid]
    if pid.startswith("LOCAL-"):
        return "Aviral"
    if pid.startswith("PT-") and len(pid) >= 7:
        return f"Patient {pid[-4:]}"
    return "Patient"


def get_latest_self_learned_participant() -> str | None:
    """Return the participant ID of the patient profile last opened or clicked in the Self-Learning Model,
    or most recently updated."""
    state = load_state()
    people = state.get("people", {})
    if not people:
        return state.get("active_participant_id")

    # 1. If an explicit self-learning selection was recorded in state, prioritize it directly
    last_sl = state.get("last_self_learning_opened_id")
    if last_sl and str(last_sl) in people:
        return str(last_sl)

    # 2. Check personal_twin_events.jsonl from newest to oldest for self_learning_patient_opened
    if EVENTS_PATH.exists():
        try:
            with open(EVENTS_PATH, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line in reversed(lines):
                if not line.strip():
                    continue
                try:
                    ev = json.loads(line)
                    if ev.get("kind") == "self_learning_patient_opened":
                        ev_pid = ev.get("participant_id")
                        if ev_pid and str(ev_pid) in people:
                            if not any(str(ev_pid).startswith(pfx) for pfx in ("PT-PCOS-", "PT-ENDO-", "PT-DIAB-", "PT-POTS-", "PT-THYR-", "DEMO-", "LOCAL-")):
                                return str(ev_pid)
                except Exception:
                    continue
            for line in reversed(lines):
                if not line.strip():
                    continue
                try:
                    ev = json.loads(line)
                    if ev.get("kind") == "participant_selected":
                        ev_pid = ev.get("participant_id")
                        if ev_pid and str(ev_pid) in people:
                            if not any(str(ev_pid).startswith(pfx) for pfx in ("PT-PCOS-", "PT-ENDO-", "PT-DIAB-", "PT-POTS-", "PT-THYR-", "DEMO-", "LOCAL-")):
                                return str(ev_pid)
                except Exception:
                    continue
        except Exception:
            pass

    # 3. If active_participant_id is set to a valid non-synthetic person, respect it
    active_pid = state.get("active_participant_id")
    if active_pid and str(active_pid) in people:
        if not any(str(active_pid).startswith(pfx) for pfx in ("PT-PCOS-", "PT-ENDO-", "PT-DIAB-", "PT-POTS-", "PT-THYR-", "DEMO-", "LOCAL-")):
            return str(active_pid)

    # 4. Filter for real patient profiles, excluding synthetic placeholders
    real_candidates = [
        pid for pid in people.keys()
        if not any(pid.startswith(pfx) for pfx in ("PT-PCOS-", "PT-ENDO-", "PT-DIAB-", "PT-POTS-", "PT-THYR-", "DEMO-", "LOCAL-"))
    ]
    candidates = real_candidates if real_candidates else list(people.keys())

    def _score(pid: str) -> float:
        rec = people[pid]
        prof = rec.get("profile", {}) if isinstance(rec, dict) else {}
        learn = rec.get("learning", {}) if isinstance(rec, dict) else {}
        return float(
            prof.get("last_opened_at")
            or prof.get("updated_at")
            or learn.get("updated_at")
            or (rec.get("updated_at") if isinstance(rec, dict) else 0)
            or learn.get("last_observation_ts")
            or (rec.get("created_at") if isinstance(rec, dict) else 0)
            or 0.0
        )

    best_pid = max(candidates, key=_score)
    return best_pid


def list_profiles() -> list[dict[str, Any]]:
    """List profiles sorted by latest activity / updated timestamp descending (no alphabetical order)."""
    state = load_state()
    active = state.get("active_participant_id")
    latest_pid = get_latest_self_learned_participant()
    out = []
    for pid, record in state.get("people", {}).items():
        p = dict(record.get("profile", {}))
        p.setdefault("participant_id", pid)
        p["_active"] = str(pid) == str(latest_pid or active)
        learn = record.get("learning", {}) if isinstance(record, dict) else {}
        last_ts = float(
            p.get("last_opened_at")
            or p.get("updated_at")
            or learn.get("updated_at")
            or (record.get("updated_at") if isinstance(record, dict) else 0)
            or learn.get("last_observation_ts")
            or (record.get("created_at") if isinstance(record, dict) else 0)
            or 0.0
        )
        p["_last_ts"] = last_ts
        name = resolve_patient_name(pid, p)
        p["alias"] = name
        p["patient_name"] = name
        p["display_name"] = name
        out.append(p)
    return sorted(out, key=lambda p: (str(p.get("participant_id")) != str(latest_pid), -p.get("_last_ts", 0.0)))


def get_profile(participant_id: str | None = None) -> dict[str, Any]:
    state = load_state()
    pid = str(participant_id or state.get("active_participant_id") or "")
    record = state.get("people", {}).get(pid)
    prof = dict(record.get("profile", {})) if isinstance(record, dict) else {}
    if pid:
        prof.setdefault("participant_id", pid)
    name = resolve_patient_name(pid, prof)
    prof["alias"] = name
    prof["patient_name"] = name
    prof["display_name"] = name
    return prof


def get_active_participant() -> str | None:
    state = load_state()
    active = state.get("active_participant_id")
    if active and active in state.get("people", {}):
        return str(active)
    latest = get_latest_self_learned_participant()
    if latest:
        return str(latest)
    people = state.get("people", {})
    if people:
        return str(next(iter(people.keys())))
    return None


def get_learning(participant_id: str | None = None) -> dict[str, Any]:
    state = load_state()
    pid = str(participant_id or state.get("active_participant_id") or "")
    record = state.get("people", {}).get(pid)
    if isinstance(record, dict) and isinstance(record.get("learning"), dict):
        return dict(record["learning"])
    return _empty_learning()


def ensure_person(participant_id: str, profile: dict[str, Any] | None = None, make_active: bool = False) -> dict[str, Any]:
    state = load_state()
    pid = str(participant_id)
    record = state.setdefault("people", {}).setdefault(pid, {"profile": {}, "learning": _empty_learning()})
    record.setdefault("profile", {})
    record.setdefault("learning", _empty_learning())
    if profile:
        record["profile"].update(dict(profile))
    record["profile"].setdefault("participant_id", pid)
    if make_active or not state.get("active_participant_id"):
        state["active_participant_id"] = pid
    _sync_aliases(state)
    upsert_state(state)
    return state


def save_profile(profile: dict[str, Any], set_active: bool = True) -> dict[str, Any]:
    pid = str(profile.get("participant_id") or "")
    if not pid:
        raise ValueError("profile requires participant_id")
    state = load_state()
    record = state.setdefault("people", {}).setdefault(pid, {"profile": {}, "learning": _empty_learning()})
    record["profile"] = dict(profile)
    record["profile"]["participant_id"] = pid
    record.setdefault("learning", _empty_learning())
    if set_active:
        if not (pid.startswith("DEMO-") or pid.startswith("PT-PCOS-") or pid.startswith("LOCAL-")):
            state["active_participant_id"] = pid
    _sync_aliases(state)
    upsert_state(state)
    return state


def select_participant(participant_id: str, is_self_learning: bool = False) -> dict[str, Any]:
    state = load_state()
    pid = str(participant_id)
    if pid not in state.get("people", {}):
        raise KeyError(f"Unknown participant: {pid}")
    now = time.time()
    state["active_participant_id"] = pid
    state["updated_at"] = now
    if is_self_learning:
        state["last_self_learning_opened_id"] = pid

    rec = state["people"].get(pid, {})
    if isinstance(rec, dict):
        rec["updated_at"] = now
        prof = rec.setdefault("profile", {})
        if isinstance(prof, dict):
            prof["updated_at"] = now
            prof["last_opened_at"] = now

    _sync_aliases(state)
    upsert_state(state)
    event_kind = "self_learning_patient_opened" if is_self_learning else "participant_selected"
    append_event({"kind": event_kind, "participant_id": pid, "ts": now})
    return state


def record_self_learning_selection(participant_id: str) -> dict[str, Any]:
    """Explicitly record that a patient file was clicked or opened in the Self-Learning Model."""
    return select_participant(participant_id, is_self_learning=True)


def remove_profile(participant_id: str) -> None:
    state = load_state()
    pid = str(participant_id)
    state.get("people", {}).pop(pid, None)
    if state.get("active_participant_id") == pid:
        state["active_participant_id"] = next(iter(state.get("people", {})), None)
    _sync_aliases(state)
    upsert_state(state)
    append_event({"kind": "profile_removed", "participant_id": pid})


def replace_learning(participant_id: str, learning: dict[str, Any]) -> None:
    state = load_state()
    pid = str(participant_id)
    if pid not in state.get("people", {}):
        ensure_person(pid, make_active=False)
        state = load_state()
    state["people"][pid]["learning"] = dict(learning)
    if state.get("active_participant_id") == pid:
        _sync_aliases(state)
    upsert_state(state)


def upsert_state(state: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    state = _migrate(state)
    now = time.time()
    state["updated_at"] = now
    state["created_at"] = state.get("created_at") or now
    _sync_aliases(state)
    payload_str = json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False)
    tmp_path = STATE_PATH.with_suffix(f".tmp.{os.getpid()}.{time.time()}")
    try:
        tmp_path.write_text(payload_str, encoding="utf-8")
        os.replace(tmp_path, STATE_PATH)
    except Exception:
        # Fallback to direct write if rename fails
        STATE_PATH.write_text(payload_str, encoding="utf-8")
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def append_event(event: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = dict(event)
    payload.setdefault("participant_id", load_state().get("active_participant_id"))
    payload.setdefault("ts", time.time())
    with EVENTS_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def profile_summary(profile: dict[str, Any] | None = None) -> str:
    p = profile if profile is not None else load_state().get("profile", {})
    parts = []
    for key, label, suffix in [
        ("age_years", "Age", "y"), ("height_cm", "Height", "cm"),
        ("weight_kg", "Weight", "kg"), ("bmi", "BMI", ""),
        ("sex", "Sex", ""), ("usual_cycle_length_days", "Cycle", "d"),
        ("resting_hr_bpm", "Baseline HR", " bpm"),
        ("fitzpatrick_scale", "Skin", ""),
        ("sensor_wear_location", "Sensor", ""),
        ("step_goal", "Step Goal", " steps"),
    ]:
        value = p.get(key)
        if value not in (None, ""):
            parts.append(f"{label} {value}{suffix}")
    return " • ".join(parts) if parts else "Profile not configured"
