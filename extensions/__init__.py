"""ENDO-TWIN extensions (isolated). Inactive unless ENDO_EXT=1.

Nothing in the existing app imports this package; it is opt-in only.
Research / wellness use only — not a medical device.
"""
import os


def enabled() -> bool:
    return os.environ.get("ENDO_EXT", "0").strip().lower() in {"1", "true", "yes", "on"}
