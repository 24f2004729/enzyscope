"""
Statistical methods and scientific comparisons module.
"""

from enzyscope.statistics.comparisons import (
    ComparabilityCheck,
    ComparisonResult,
    check_comparability,
    compare_candidates,
    compute_cliffs_delta,
    compute_cohens_d,
)
from enzyscope.statistics.descriptive import compute_distribution_metrics
from enzyscope.statistics.multiple_testing import (
    adjust_pvalues_bh,
    adjust_pvalues_bonferroni,
)
from enzyscope.statistics.uncertainty import bootstrap_mean_ci

__all__ = [
    "ComparabilityCheck",
    "ComparisonResult",
    "check_comparability",
    "compare_candidates",
    "compute_cliffs_delta",
    "compute_cohens_d",
    "compute_distribution_metrics",
    "adjust_pvalues_bh",
    "adjust_pvalues_bonferroni",
    "bootstrap_mean_ci",
]
