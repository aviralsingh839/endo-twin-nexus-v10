"""Layer 1 deterministic red flags -> REFER. Layer 2 conformal set over {routine, monitor, refer}."""
from __future__ import annotations

from ..core import ExtensionOutput, MondrianConformal, Provenance

MODEL_VERSION = "asahahub-triage-0.1"
LABELS = ("routine", "monitor", "refer")

# name -> predicate on observation dict (missing keys never trigger, never reassure)
RED_FLAGS = {
    "spo2_lt_92": lambda o: o.get("spo2") is not None and o["spo2"] < 92,
    "hr_gt_130": lambda o: o.get("hr") is not None and o["hr"] > 130,
    "hr_lt_40": lambda o: o.get("hr") is not None and o["hr"] < 40,
    "skin_temp_gt_38_5": lambda o: o.get("skin_temp") is not None and o["skin_temp"] > 38.5,
    "syncope": lambda o: bool(o.get("syncope")),
    "heavy_bleeding": lambda o: bool(o.get("heavy_bleeding")),
    "severe_pain": lambda o: (o.get("pain_score") or 0) >= 8,
    "pregnancy_with_pain": lambda o: bool(o.get("pregnant")) and (o.get("pain_score") or 0) >= 5,
}


def _out(route, pset, flags, obs, calib, msg):
    return ExtensionOutput(value={"route": route}, uncertainty_set=pset, quality_flags=flags,
                           provenance=Provenance(MODEL_VERSION, {"obs_keys": sorted(obs)}, calib), message=msg)


def triage(obs: dict, probs=None, conformal: MondrianConformal | None = None, subgroup: dict | None = None):
    fired = [k for k, f in RED_FLAGS.items() if f(obs)]
    if fired:
        return _out("REFER", None, [f"red_flag:{k}" for k in fired], obs, "rules",
                    "red flag present - refer to a clinician")
    if probs is None or conformal is None:
        return _out("REFER", list(LABELS), ["no_model_abstain"], obs, "none",
                    "abstain - cannot assess; this is not a reassurance - refer")
    pset = conformal.predict_set(probs, subgroup or {})
    calib = conformal.calibration_version
    if "refer" in pset or len(pset) in (0, len(LABELS)):
        flag = "conformal_abstain" if len(pset) in (0, len(LABELS)) else "conformal_refer"
        return _out("REFER", pset, [flag], obs, calib,
                    "refer to a clinician" + ("; abstain is not a reassurance" if flag == "conformal_abstain" else ""))
    route = "MONITOR" if "monitor" in pset else "ROUTINE"  # {routine,monitor} -> conservative MONITOR
    return _out(route, pset, [] if len(pset) == 1 else ["ambiguous_upgraded"], obs, calib,
                "research/wellness trend - discuss with clinician")
