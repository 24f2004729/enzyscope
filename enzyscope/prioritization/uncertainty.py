"""
Sensitivity analysis for candidate rankings under weight perturbations.
Evaluates ranking robustness and identifies sensitive positions.
"""

from typing import Dict, List, Tuple
import numpy as np
from pydantic import BaseModel, Field
from scipy import stats

from enzyscope.domain.entities import PrioritizationCandidateScore
from enzyscope.prioritization.evidence import CandidateEvidenceProfile
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)


class SensitivityAnalysisReport(BaseModel):
    is_sensitive: bool
    mean_rank_correlation: float
    max_rank_displacement: int
    most_volatile_candidates: List[Tuple[str, int]] = Field(default_factory=list)
    interpretation: str
    perturbations_tested: int


def run_weight_sensitivity_analysis(
    profiles: Dict[str, CandidateEvidenceProfile],
    base_config: PrioritizationConfig,
    perturbation_pct: float = 0.20,
) -> SensitivityAnalysisReport:
    """
    Evaluates whether the candidate ranking shifts substantially when criterion weights
    are perturbed by ±20%.
    """
    base_ranked = rank_candidates(profiles, base_config)
    base_ranks: Dict[str, int] = {
        c.candidate_id: c.rank
        for c in base_ranked
        if c.rank is not None
    }

    if len(base_ranks) < 2 or not base_config.criteria:
        return SensitivityAnalysisReport(
            is_sensitive=False,
            mean_rank_correlation=1.0,
            max_rank_displacement=0,
            interpretation="Fewer than 2 scored candidates; sensitivity analysis not applicable.",
            perturbations_tested=0,
        )

    correlations: List[float] = []
    displacements: Dict[str, int] = {cid: 0 for cid in base_ranks}
    tested_count = 0

    # Perturb each criterion weight up and down
    for idx, crit in enumerate(base_config.criteria):
        for factor in (1.0 + perturbation_pct, 1.0 - perturbation_pct):
            perturbed_criteria = []
            for j, c in enumerate(base_config.criteria):
                w = c.weight * factor if j == idx else c.weight
                perturbed_criteria.append(c.model_copy(update={"weight": max(0.01, w)}))

            p_config = base_config.model_copy(update={"criteria": perturbed_criteria})
            p_ranked = rank_candidates(profiles, p_config)
            p_ranks: Dict[str, int] = {c.candidate_id: c.rank for c in p_ranked if c.rank is not None}

            common_ids = [cid for cid in base_ranks if cid in p_ranks]
            if len(common_ids) >= 2:
                r1 = [base_ranks[cid] for cid in common_ids]
                r2 = [p_ranks[cid] for cid in common_ids]
                corr, _ = stats.spearmanr(r1, r2)
                if not np.isnan(corr):
                    correlations.append(float(corr))

                for cid in common_ids:
                    disp = abs(base_ranks[cid] - p_ranks[cid])
                    if disp > displacements[cid]:
                        displacements[cid] = disp

            tested_count += 1

    mean_corr = float(np.mean(correlations)) if correlations else 1.0
    max_disp = max(displacements.values()) if displacements else 0

    # Sort volatile candidates
    sorted_disp = sorted(displacements.items(), key=lambda kv: kv[1], reverse=True)
    volatile = [(cid, d) for cid, d in sorted_disp if d > 0]

    is_sens = mean_corr < 0.85 or max_disp >= 2

    if is_sens:
        interp = (
            f"Ranking is moderately sensitive to weight changes (mean Spearman rho = {mean_corr:.2f}, "
            f"max candidate displacement = {max_disp} positions). Prioritization reflects the specific "
            f"weighting trade-off and should not be viewed as an absolute ranking."
        )
    else:
        interp = (
            f"Ranking is robust to ±{int(perturbation_pct*100)}% weight perturbations "
            f"(mean Spearman rho = {mean_corr:.2f}, max displacement = {max_disp})."
        )

    return SensitivityAnalysisReport(
        is_sensitive=is_sens,
        mean_rank_correlation=round(mean_corr, 3),
        max_rank_displacement=max_disp,
        most_volatile_candidates=volatile,
        interpretation=interp,
        perturbations_tested=tested_count,
    )
