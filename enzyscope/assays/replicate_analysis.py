"""
Replicate analysis and uncertainty quantification.
Computes sample-level statistics, confidence intervals, and coefficient of variation
with near-zero guards and replicate semantic tracking.
"""

from collections import defaultdict
import math
from typing import Dict, List, Optional, Tuple
import numpy as np
from scipy import stats

from enzyscope.domain.entities import ExperimentalObservation, ReplicateSummary
from enzyscope.domain.enums import ReplicateType


def calculate_replicate_summary(
    observations: List[ExperimentalObservation],
    alpha: float = 0.05,
) -> Optional[ReplicateSummary]:
    """
    Computes rigorous descriptive statistics for a collection of replicate observations.
    Filters out observations marked as is_excluded.
    """
    valid_obs = [obs for obs in observations if not obs.is_excluded]
    if not valid_obs:
        return None

    first = valid_obs[0]
    sample_id = first.sample_id
    candidate_id = first.candidate_id
    variant_id = first.variant_id
    assay_id = first.assay_id
    batch_id = first.batch_id
    units = first.normalized_units or first.original_units

    # Use normalized measurements if available, else raw
    values = np.array([
        obs.normalized_measurement if obs.normalized_measurement is not None else obs.raw_measurement
        for obs in valid_obs
    ], dtype=float)

    n = len(values)
    mean_val = float(np.mean(values))
    median_val = float(np.median(values))
    min_val = float(np.min(values))
    max_val = float(np.max(values))

    # Standard deviation (sample standard deviation with ddof=1 for n >= 2)
    if n > 1:
        sd_val = float(np.std(values, ddof=1))
        se_val = float(sd_val / math.sqrt(n))
        # Student's t critical value for two-tailed (1 - alpha) interval
        t_crit = float(stats.t.ppf(1.0 - alpha / 2.0, df=n - 1))
        ci_lower = mean_val - t_crit * se_val
        ci_upper = mean_val + t_crit * se_val
    else:
        sd_val = 0.0
        se_val = 0.0
        ci_lower = mean_val
        ci_upper = mean_val

    # Coefficient of variation (CV = std / mean)
    # CV is only statistically meaningful for strictly positive, ratio-scale quantities
    # and when the mean is far from zero.
    cv_val: Optional[float] = None
    cv_is_reliable = True
    if abs(mean_val) < 1e-6 or mean_val <= 0:
        cv_is_reliable = False
    elif n > 1:
        cv_val = float(sd_val / mean_val)
        if cv_val > 2.0:  # unusually noisy or near-zero denominator artifact
            cv_is_reliable = False

    # Determine replicate semantics: if any are biological, mark biological
    rep_types = {obs.replicate_type for obs in valid_obs}
    overall_rep_type = ReplicateType.BIOLOGICAL if ReplicateType.BIOLOGICAL in rep_types else ReplicateType.TECHNICAL

    outlier_count = sum(1 for obs in valid_obs if "OUTLIER" in " ".join(obs.validation_flags))

    return ReplicateSummary(
        sample_id=sample_id,
        candidate_id=candidate_id,
        variant_id=variant_id,
        assay_id=assay_id,
        batch_id=batch_id,
        replicate_type=overall_rep_type,
        n_observations=n,
        mean=mean_val,
        median=median_val,
        std_dev=sd_val,
        std_error=se_val,
        ci_95_lower=ci_lower,
        ci_95_upper=ci_upper,
        min_value=min_val,
        max_value=max_val,
        cv=cv_val,
        cv_is_reliable=cv_is_reliable,
        outlier_count=outlier_count,
        units=units,
    )


def summarize_all_replicates(
    observations: List[ExperimentalObservation],
    group_by_batch: bool = True,
) -> List[ReplicateSummary]:
    """
    Groups observations by sample (and optionally batch) and computes replicate summaries.
    """
    groups: Dict[Tuple, List[ExperimentalObservation]] = defaultdict(list)
    for obs in observations:
        if group_by_batch:
            key = (obs.assay_id, obs.batch_id, obs.sample_id)
        else:
            key = (obs.assay_id, obs.candidate_id or obs.sample_id)
        groups[key].append(obs)

    summaries = []
    for key, group_obs in groups.items():
        summary = calculate_replicate_summary(group_obs)
        if summary is not None:
            summaries.append(summary)

    return sorted(summaries, key=lambda s: (s.assay_id, s.sample_id))
