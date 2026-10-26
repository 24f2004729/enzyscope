"""
Descriptive statistics and distribution summaries for experimental measurements.
"""

from typing import Any, Dict, List, Optional
import numpy as np
from scipy import stats


def compute_distribution_metrics(values: List[float]) -> Dict[str, Any]:
    """Computes comprehensive distribution metrics for numeric array."""
    clean = [v for v in values if not np.isnan(v) and not np.isinf(v)]
    if not clean:
        return {}

    arr = np.array(clean, dtype=float)
    n = len(arr)
    mean_val = float(np.mean(arr))
    median_val = float(np.median(arr))
    sd_val = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    se_val = float(sd_val / np.sqrt(n)) if n > 0 else 0.0

    q25, q75 = (float(np.percentile(arr, 25)), float(np.percentile(arr, 75))) if n >= 4 else (None, None)
    iqr = float(q75 - q25) if q25 is not None and q75 is not None else None

    skew = float(stats.skew(arr)) if n >= 3 else None
    kurt = float(stats.kurtosis(arr)) if n >= 4 else None

    return {
        "n": n,
        "mean": mean_val,
        "median": median_val,
        "std_dev": sd_val,
        "std_err": se_val,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "q25": q25,
        "q75": q75,
        "iqr": iqr,
        "skewness": skew,
        "kurtosis": kurt,
    }
