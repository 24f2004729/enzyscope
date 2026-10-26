"""
Pairwise candidate and variant statistical comparisons.
Performs pre-comparison comparability validation (assay compatibility, unit match,
batch confounding, replicate adequacy) before executing hypothesis tests and effect-size calculations.
"""

from typing import List, Optional, Tuple
import math
import numpy as np
from pydantic import BaseModel, Field
from scipy import stats

from enzyscope.domain.entities import ExperimentalObservation
from enzyscope.domain.exceptions import IncomparableAssaysError, IncompatibleUnitsError


class ComparabilityCheck(BaseModel):
    is_comparable: bool
    reasons_blocking: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class ComparisonResult(BaseModel):
    candidate_a: str
    candidate_b: str
    assay_id: str
    units: str
    n_a: int
    n_b: int
    mean_a: float
    mean_b: float
    mean_diff: float  # mean_a - mean_b
    std_a: float
    std_b: float
    # Hypothesis test results
    welch_t_stat: Optional[float]
    welch_p_val: Optional[float]
    mann_whitney_u: Optional[float]
    mann_whitney_p: Optional[float]
    # Effect sizes
    cohens_d: Optional[float]
    cliffs_delta: Optional[float]
    # Practical and statistical summary
    is_statistically_significant: bool
    practical_significance: str
    warnings: List[str] = Field(default_factory=list)


def check_comparability(
    obs_a: List[ExperimentalObservation],
    obs_b: List[ExperimentalObservation],
) -> ComparabilityCheck:
    """
    Verifies that two candidate groups can be legitimately compared without confounding.
    """
    blocking: List[str] = []
    warnings: List[str] = []

    if not obs_a or not obs_b:
        blocking.append("One or both candidate observation sets are empty.")
        return ComparabilityCheck(is_comparable=False, reasons_blocking=blocking)

    # 1. Assay ID compatibility
    assays_a = {o.assay_id for o in obs_a}
    assays_b = {o.assay_id for o in obs_b}
    if assays_a != assays_b or len(assays_a) > 1:
        blocking.append(f"Incompatible assays: Candidate A has {assays_a}, Candidate B has {assays_b}.")

    # 2. Units compatibility
    units_a = {o.normalized_units or o.original_units for o in obs_a}
    units_b = {o.normalized_units or o.original_units for o in obs_b}
    if units_a != units_b:
        blocking.append(f"Incompatible units: Candidate A has {units_a}, Candidate B has {units_b}.")

    # 3. Batch confounding check
    batches_a = {o.batch_id for o in obs_a}
    batches_b = {o.batch_id for o in obs_b}
    overlap = batches_a.intersection(batches_b)
    if not overlap:
        warnings.append(
            f"Confounded batches: Candidate A was tested exclusively in {batches_a} "
            f"while Candidate B was tested in {batches_b}. Differences may be batch artifacts."
        )

    # 4. Replicate counts check
    valid_a = [o for o in obs_a if not o.is_excluded]
    valid_b = [o for o in obs_b if not o.is_excluded]
    if len(valid_a) < 2 or len(valid_b) < 2:
        warnings.append(
            f"Low replicate count (n_a={len(valid_a)}, n_b={len(valid_b)}). "
            f"Parametric p-values and effect sizes will have wide uncertainty."
        )

    return ComparabilityCheck(
        is_comparable=len(blocking) == 0,
        reasons_blocking=blocking,
        warnings=warnings,
    )


def compute_cohens_d(x: np.ndarray, y: np.ndarray) -> Optional[float]:
    """Computes Cohen's d using pooled sample standard deviation."""
    nx, ny = len(x), len(y)
    if nx < 2 or ny < 2:
        return None
    vx = np.var(x, ddof=1)
    vy = np.var(y, ddof=1)
    pooled_sd = math.sqrt(((nx - 1) * vx + (ny - 1) * vy) / (nx + ny - 2))
    if pooled_sd < 1e-9:
        return 0.0
    return float((np.mean(x) - np.mean(y)) / pooled_sd)


def compute_cliffs_delta(x: np.ndarray, y: np.ndarray) -> Optional[float]:
    """Computes Cliff's delta non-parametric effect size: (#(x > y) - #(x < y)) / (nx * ny)."""
    nx, ny = len(x), len(y)
    if nx == 0 or ny == 0:
        return None
    # Pairwise comparisons
    diffs = np.subtract.outer(x, y)
    more = np.sum(diffs > 0)
    less = np.sum(diffs < 0)
    return float((more - less) / (nx * ny))


def compare_candidates(
    obs_a: List[ExperimentalObservation],
    obs_b: List[ExperimentalObservation],
    name_a: str = "Candidate A",
    name_b: str = "Candidate B",
    alpha: float = 0.05,
) -> ComparisonResult:
    """
    Executes a defensible statistical comparison between two candidates.
    Raises IncomparableAssaysError or IncompatibleUnitsError if fundamental assumptions are violated.
    """
    check = check_comparability(obs_a, obs_b)
    if not check.is_comparable:
        if any("assay" in r.lower() for r in check.reasons_blocking):
            raise IncomparableAssaysError("; ".join(check.reasons_blocking))
        if any("unit" in r.lower() for r in check.reasons_blocking):
            raise IncompatibleUnitsError("; ".join(check.reasons_blocking))
        raise IncomparableAssaysError("; ".join(check.reasons_blocking))

    clean_a = [o for o in obs_a if not o.is_excluded]
    clean_b = [o for o in obs_b if not o.is_excluded]

    vals_a = np.array([
        o.normalized_measurement if o.normalized_measurement is not None else o.raw_measurement
        for o in clean_a
    ], dtype=float)

    vals_b = np.array([
        o.normalized_measurement if o.normalized_measurement is not None else o.raw_measurement
        for o in clean_b
    ], dtype=float)

    na, nb = len(vals_a), len(vals_b)
    mean_a = float(np.mean(vals_a))
    mean_b = float(np.mean(vals_b))
    std_a = float(np.std(vals_a, ddof=1)) if na > 1 else 0.0
    std_b = float(np.std(vals_b, ddof=1)) if nb > 1 else 0.0
    mean_diff = mean_a - mean_b

    # Welch's t-test
    welch_t = None
    welch_p = None
    if na >= 2 and nb >= 2:
        res_t = stats.ttest_ind(vals_a, vals_b, equal_var=False)
        welch_t = float(res_t.statistic) if not np.isnan(res_t.statistic) else None
        welch_p = float(res_t.pvalue) if not np.isnan(res_t.pvalue) else None

    # Mann-Whitney U
    mwu_u = None
    mwu_p = None
    if na >= 3 and nb >= 3:
        res_u = stats.mannwhitneyu(vals_a, vals_b, alternative="two-sided")
        mwu_u = float(res_u.statistic) if not np.isnan(res_u.statistic) else None
        mwu_p = float(res_u.pvalue) if not np.isnan(res_u.pvalue) else None

    d = compute_cohens_d(vals_a, vals_b)
    delta = compute_cliffs_delta(vals_a, vals_b)

    is_sig = (welch_p is not None and welch_p < alpha)

    # Practical significance synthesis
    if d is not None:
        abs_d = abs(d)
        if abs_d >= 0.8:
            effect_desc = "Large effect size"
        elif abs_d >= 0.5:
            effect_desc = "Moderate effect size"
        elif abs_d >= 0.2:
            effect_desc = "Small effect size"
        else:
            effect_desc = "Negligible effect size"
    else:
        effect_desc = "Insufficient sample size to estimate effect size"

    units = clean_a[0].normalized_units or clean_a[0].original_units

    return ComparisonResult(
        candidate_a=name_a,
        candidate_b=name_b,
        assay_id=clean_a[0].assay_id,
        units=units,
        n_a=na,
        n_b=nb,
        mean_a=mean_a,
        mean_b=mean_b,
        mean_diff=mean_diff,
        std_a=std_a,
        std_b=std_b,
        welch_t_stat=welch_t,
        welch_p_val=welch_p,
        mann_whitney_u=mwu_u,
        mann_whitney_p=mwu_p,
        cohens_d=d,
        cliffs_delta=delta,
        is_statistically_significant=is_sig,
        practical_significance=effect_desc,
        warnings=check.warnings,
    )
