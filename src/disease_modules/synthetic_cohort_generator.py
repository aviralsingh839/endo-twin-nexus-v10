"""Synthetic Clinical Cohort Generative Engine for ENDO-TWIN NEXUS.

DEPRECATION / REDIRECTION NOTICE:
This module has been relocated to `src.synthetic_for_testing.synthetic_cohort_generator`.
Synthetic cohort generators are strictly reserved for unit testing and UI simulation.
They MUST NEVER be used in clinical evaluations, test sets, or reported performance metrics.
All generated rows are stamped with source_provenance='SYNTHETIC'.
"""
from src.synthetic_for_testing.synthetic_cohort_generator import (
    SyntheticCohortGenerator,
    SyntheticCohortMetrics,
)

__all__ = ["SyntheticCohortGenerator", "SyntheticCohortMetrics"]
