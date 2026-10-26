"""
Batch analysis and cross-plate diagnostic assessment.
Detects potential batch effects, control shifts, and plate artifacts across runs.
"""

from collections import defaultdict
from typing import Dict, List, Optional
import numpy as np
from pydantic import BaseModel, Field
from scipy import stats

from enzyscope.domain.entities import ExperimentalObservation
from enzyscope.domain.enums import ControlRole


class BatchEffectDiagnostic(BaseModel):
    assay_id: str
    n_batches: int
    batches: List[str]
    control_means_by_batch: Dict[str, float]
    inter_batch_cv: Optional[float]
    test_method: str
    statistic: Optional[float]
    p_value: Optional[float]
    has_significant_batch_shift: bool
    interpretation: str
    warnings: List[str] = Field(default_factory=list)


def evaluate_batch_effects(
    observations: List[ExperimentalObservation],
    assay_id: str,
    alpha: float = 0.05,
) -> Optional[BatchEffectDiagnostic]:
    """
    Evaluates whether reference controls exhibit significant inter-batch variation.
    Uses one-way ANOVA (or Kruskal-Wallis if n < 5 per batch) across batches.
    """
    filtered = [
        o for o in observations
        if o.assay_id == assay_id and not o.is_excluded and o.control_role in (
            ControlRole.REFERENCE_CANDIDATE,
            ControlRole.POSITIVE_CONTROL,
        )
    ]

    batch_groups: Dict[str, List[float]] = defaultdict(list)
    for obs in filtered:
        batch_groups[obs.batch_id].append(obs.raw_measurement)

    batches = sorted(batch_groups.keys())
    if len(batches) < 2:
        return None  # Only 1 batch; batch effect comparison across runs not possible

    group_arrays = [np.array(batch_groups[b], dtype=float) for b in batches if len(batch_groups[b]) > 0]
    if len(group_arrays) < 2:
        return None

    means = {b: float(np.mean(batch_groups[b])) for b in batches if len(batch_groups[b]) > 0}
    mean_vals = np.array(list(means.values()), dtype=float)

    grand_mean = float(np.mean(mean_vals))
    inter_batch_cv = float(np.std(mean_vals, ddof=1) / grand_mean) if grand_mean > 1e-6 and len(mean_vals) > 1 else None

    # Check sample sizes in each batch
    min_n = min(len(g) for g in group_arrays)
    warnings: List[str] = []

    if min_n >= 3:
        # One-way ANOVA
        res = stats.f_oneway(*group_arrays)
        test_method = "One-way ANOVA on reference controls"
        stat_val = float(res.statistic) if not np.isnan(res.statistic) else None
        p_val = float(res.pvalue) if not np.isnan(res.pvalue) else None
    else:
        # Nonparametric Kruskal-Wallis test
        try:
            res = stats.kruskal(*group_arrays)
            test_method = "Kruskal-Wallis H-test on reference controls"
            stat_val = float(res.statistic) if not np.isnan(res.statistic) else None
            p_val = float(res.pvalue) if not np.isnan(res.pvalue) else None
        except Exception:
            test_method = "Descriptive comparison only"
            stat_val = None
            p_val = None
            warnings.append("Insufficient observations per batch for hypothesis testing.")

    is_significant = False
    if p_val is not None and p_val < alpha:
        is_significant = True
        interp = (
            f"Statistically significant shift detected in reference controls across batches "
            f"(p = {p_val:.4g} < {alpha}). Cross-batch candidate comparisons must be normalized "
            f"or interpreted with caution."
        )
    else:
        interp = (
            "No statistically significant difference in reference controls across batches detected "
            f"(p = {p_val:.4g if p_val is not None else 'N/A'})."
        )

    return BatchEffectDiagnostic(
        assay_id=assay_id,
        n_batches=len(batches),
        batches=batches,
        control_means_by_batch=means,
        inter_batch_cv=inter_batch_cv,
        test_method=test_method,
        statistic=stat_val,
        p_value=p_val,
        has_significant_batch_shift=is_significant,
        interpretation=interp,
        warnings=warnings,
    )
