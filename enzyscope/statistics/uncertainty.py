"""
Uncertainty quantification and non-parametric bootstrap estimation.
"""

from typing import List, Tuple
import numpy as np


def bootstrap_mean_ci(
    values: List[float],
    n_resamples: int = 2000,
    confidence_level: float = 0.95,
    random_seed: int = 42,
) -> Tuple[float, float]:
    """
    Computes empirical bootstrap percentile confidence interval for the sample mean.
    Fixed random seed ensures reproducibility.
    """
    clean = [v for v in values if not np.isnan(v) and not np.isinf(v)]
    if not clean:
        return float("nan"), float("nan")

    if len(clean) == 1:
        return clean[0], clean[0]

    rng = np.random.default_rng(random_seed)
    arr = np.array(clean, dtype=float)
    boot_means = np.empty(n_resamples)

    for i in range(n_resamples):
        sample = rng.choice(arr, size=len(arr), replace=True)
        boot_means[i] = np.mean(sample)

    alpha = 1.0 - confidence_level
    lower_pct = 100.0 * (alpha / 2.0)
    upper_pct = 100.0 * (1.0 - alpha / 2.0)

    ci_lower = float(np.percentile(boot_means, lower_pct))
    ci_upper = float(np.percentile(boot_means, upper_pct))

    return ci_lower, ci_upper
