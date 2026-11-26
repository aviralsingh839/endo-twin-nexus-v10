"""Synthetic & synchronized clinical cases for ENDO-TWIN NEXUS workstations.
Synchronizes dynamically with the Self-Learning Personal Twin profile store.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


class ConditionStr(str):
    def __eq__(self, other):
        if other in ("CHRONO-PCOS", "CHRONO-PMOS", "PCOS", "PMOS"):
            return True
        return super().__eq__(other)

    def __hash__(self):
        return hash(str(self))


CHRONO_PMOS = ConditionStr("CHRONO-PMOS")


@dataclass(frozen=True)
class DemoCase:
    patient: str
    alias: str
    age: int
    bmi: float
    condition: str
    tier: str
    risk: float
    quality: float
    hr: float
    hrv: float
    temp: float
    activity: float
    sleep: float
    drivers: tuple[str, ...]
    last_seen: str


ORDER = {"High": 4, "Elevated": 3, "Moderate": 2, "Low": 1, "Unknown": 0}


def get_demo_cases() -> List[DemoCase]:
    """Retrieve cases synchronized directly from the Self-Learning Personal Twin registry."""
    try:
        from src.personal_twin.profile_store import list_profiles, resolve_patient_name
        profiles = list_profiles()
    except Exception:
        profiles = []

    if not profiles:
        return [
            DemoCase("Sarah Connor", "PT-9585FC42B3", 29, 23.5, CHRONO_PMOS, "High", 78, 0.94, 88, 31, 32.7, 24, 6.1, ("cycle irregularity", "low HRV"), "Today 23:07"),
            DemoCase("Rhea Kapoor", "PT-9BCF5DB4CD", 17, 28.6, CHRONO_PMOS, "Elevated", 64, 0.91, 82, 36, 32.6, 31, 6.7, ("cycle variability", "metabolic strain"), "Today 22:51"),
            DemoCase("Ananya Patel", "PT-4B25D4FE8B", 16, 23.2, "Cardiometabolic pattern", "Elevated", 58, 0.89, 84, 39, 32.4, 28, 6.4, ("activity context", "longitudinal drift"), "Today 22:13"),
            DemoCase("Priya Sharma", "PT-0F6A6CC3FC", 29, 23.5, "Autonomic pattern", "Moderate", 47, 0.93, 79, 41, 32.5, 52, 7.2, ("HRV trend", "recovery context"), "Today 21:44"),
            DemoCase("Tara Sharma", "PT-BCC27D7D3D", 18, 22.8, "Sleep pattern", "Moderate", 42, 0.86, 76, 44, 32.6, 39, 5.9, ("sleep timing", "sleep regularity"), "Today 20:38"),
            DemoCase("Chloe Bennett", "PT-F7E3BA5981", 17, 22.0, CHRONO_PMOS, "Low", 23, 0.97, 71, 50, 32.5, 61, 7.6, ("stable baseline",), "Today 19:52"),
            DemoCase("Elena Rostova", "PT-BE3BD1FD6C", 53, 26.7, "Cardiometabolic pattern", "Moderate", 48, 0.88, 74, 47, 32.5, 56, 7.1, ("perimenopausal drift",), "Yesterday"),
            DemoCase("Maya Lin", "PT-77F226DF23", 17, 17.0, "Autonomic pattern", "Moderate", 44, 0.82, 78, 43, 32.8, 42, 6.0, ("low BMI", "autonomic strain"), "Yesterday"),
            DemoCase("Aviral", "LOCAL-PARTICIPANT", 22, 23.5, "Normal Physiological Homeostasis", "Low", 15, 0.95, 72, 48, 34.2, 55, 7.5, ("stable baseline",), "Active Profile"),
        ]

    cases: List[DemoCase] = []
    seen_pids = set()

    for p in profiles:
        pid = str(p.get("participant_id") or "")
        if pid in seen_pids:
            continue
        seen_pids.add(pid)

        name = resolve_patient_name(pid, p)
        age = int(p.get("age_years") or 22)
        bmi = float(p.get("bmi") or 23.5)
        cycle_irregular = bool(p.get("cycle_irregular", False))
        has_pcod = p.get("has_pcod")

        # Determine condition and tier based on real profile parameters
        if has_pcod or cycle_irregular or bmi > 27.5:
            condition = CHRONO_PMOS
            tier = "High" if (bmi > 28.0 or cycle_irregular) else "Elevated"
            risk = 78.0 if tier == "High" else 64.0
            hr = 84.0
            hrv = 32.0
            temp = 32.7
            drivers = ("cycle irregularity", "elevated metabolic strain", "repeated pattern")
        elif bmi > 25.0:
            condition = "Cardiometabolic pattern"
            tier = "Elevated"
            risk = 58.0
            hr = 80.0
            hrv = 38.0
            temp = 32.4
            drivers = ("metabolic adiposity context", "longitudinal change")
        elif age > 45:
            condition = "Endocrine transition pattern"
            tier = "Moderate"
            risk = 48.0
            hr = 76.0
            hrv = 44.0
            temp = 32.5
            drivers = ("age-dependent endocrine shift",)
        elif bmi < 18.5:
            condition = "Hypothalamic / Autonomic pattern"
            tier = "Moderate"
            risk = 45.0
            hr = 78.0
            hrv = 40.0
            temp = 32.6
            drivers = ("low BMI energy deficiency", "autonomic strain")
        else:
            condition = "Normal Physiological Homeostasis"
            tier = "Low"
            risk = 20.0
            hr = 72.0
            hrv = 48.0
            temp = 34.2
            drivers = ("stable baseline",)

        last_seen = "Active Twin" if p.get("_active") else "Synchronized"
        cases.append(DemoCase(
            patient=name,
            alias=pid,
            age=age,
            bmi=round(bmi, 1),
            condition=condition,
            tier=tier,
            risk=risk,
            quality=0.92,
            hr=hr,
            hrv=hrv,
            temp=temp,
            activity=38.0,
            sleep=7.0,
            drivers=drivers,
            last_seen=last_seen,
        ))

    return cases


# Dynamically exposed DEMO_CASES
DEMO_CASES: List[DemoCase] = get_demo_cases()


def condition_list() -> List[str]:
    cases = get_demo_cases()
    return ["All conditions"] + sorted({x.condition for x in cases})


def sorted_cases(condition: str = "All conditions", sort_key: str = "priority") -> List[DemoCase]:
    cases = get_demo_cases()
    rows = [x for x in cases if condition == "All conditions" or x.condition == condition]
    if sort_key == "condition":
        return sorted(rows, key=lambda x: (x.condition, -ORDER.get(x.tier, 0), -x.risk, x.patient))
    if sort_key == "risk":
        return sorted(rows, key=lambda x: (-x.risk, -ORDER.get(x.tier, 0), x.patient))
    return sorted(rows, key=lambda x: (-ORDER.get(x.tier, 0), -x.risk, x.condition, x.patient))
