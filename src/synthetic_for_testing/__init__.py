"""Synthetic data generators for unit and UI testing only.

WARNING: Synthetic data must NEVER appear in clinical evaluations, test sets,
or reported performance metrics. All rows generated here are tagged with
source_provenance='SYNTHETIC'.
"""
from src.synthetic_for_testing.synthetic_cohort_generator import (
    SyntheticCohortGenerator,
    SyntheticCohortMetrics,
)

__all__ = ["SyntheticCohortGenerator", "SyntheticCohortMetrics"]
