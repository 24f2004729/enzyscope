"""
Multi-criteria prioritization engine for enzyme candidates.
Calculates transparent composite scores, feature contributions, and uncertainty propagation.
Enforces strict scientific missing-data handling (never assigning default zeros).
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from pydantic import BaseModel, Field

from enzyscope.domain.entities import PrioritizationCandidateScore
from enzyscope.domain.enums import OptimizationDirection, RecommendationCategory
from enzyscope.prioritization.evidence import CandidateEvidenceProfile


class ScoringCriterion(BaseModel):
    feature_name: str
    weight: float = Field(..., gt=0.0, description="Relative criterion importance weight")
    direction: OptimizationDirection = OptimizationDirection.HIGHER_IS_BETTER
    is_required: bool = True
    description: Optional[str] = None


class PrioritizationConfig(BaseModel):
    name: str = "Standard Activity & Stability Prioritization"
    criteria: List[ScoringCriterion] = Field(default_factory=list)
    uncertainty_penalty_factor: float = 0.15
    require_all_features: bool = True


def normalize_criterion_weights(criteria: List[ScoringCriterion]) -> List[ScoringCriterion]:
    """Normalizes criteria weights so they sum to 1.0."""
    total = sum(c.weight for c in criteria)
    if total <= 1e-9:
        raise ValueError("Sum of criteria weights must be greater than zero.")
    return [
        c.model_copy(update={"weight": c.weight / total})
        for c in criteria
    ]


def rank_candidates(
    profiles: Dict[str, CandidateEvidenceProfile],
    config: PrioritizationConfig,
) -> List[PrioritizationCandidateScore]:
    """
    Ranks candidates using explainable weighted multi-criteria normalization.
    Candidates missing required features are assigned INSUFFICIENT_EVIDENCE.
    """
    if not profiles:
        return []

    norm_criteria = normalize_criterion_weights(config.criteria)
    criterion_names = [c.feature_name for c in norm_criteria]

    # Find min and max for each criterion across all profiles that have the feature
    feat_mins: Dict[str, float] = {}
    feat_maxs: Dict[str, float] = {}
    for crit in norm_criteria:
        vals = [
            prof.feature_values[crit.feature_name]
            for prof in profiles.values()
            if crit.feature_name in prof.feature_values
        ]
        if vals:
            feat_mins[crit.feature_name] = min(vals)
            feat_maxs[crit.feature_name] = max(vals)
        else:
            feat_mins[crit.feature_name] = 0.0
            feat_maxs[crit.feature_name] = 1.0

    scored_candidates: List[PrioritizationCandidateScore] = []

    for cand_id, prof in profiles.items():
        missing_crit = [
            c.feature_name for c in norm_criteria
            if c.feature_name not in prof.feature_values and (c.is_required or config.require_all_features)
        ]

        # Check eligibility and completeness
        if not prof.is_eligible:
            scored_candidates.append(
                PrioritizationCandidateScore(
                    candidate_id=cand_id,
                    candidate_name=prof.candidate_name,
                    composite_score=None,
                    recommendation=RecommendationCategory.REQUIRES_DATA_REVIEW,
                    rank=None,
                    is_eligible=False,
                    exclusion_reasons=prof.exclusion_reasons,
                    missing_features=missing_crit,
                    evidence_breakdown=prof.evidence_items,
                    explanation=f"Excluded from scoring: {'; '.join(prof.exclusion_reasons)}",
                )
            )
            continue

        if missing_crit:
            scored_candidates.append(
                PrioritizationCandidateScore(
                    candidate_id=cand_id,
                    candidate_name=prof.candidate_name,
                    composite_score=None,
                    recommendation=RecommendationCategory.INSUFFICIENT_EVIDENCE,
                    rank=None,
                    is_eligible=True,
                    missing_features=missing_crit,
                    evidence_breakdown=prof.evidence_items,
                    explanation=(
                        f"Insufficient evidence for ranking: missing required assay measurements "
                        f"({', '.join(missing_crit)}). Missing features are never assumed to be zero."
                    ),
                )
            )
            continue

        # Compute normalized score for each criterion
        composite = 0.0
        contributions: Dict[str, float] = {}
        raw_vals: Dict[str, float] = {}
        var_components = 0.0

        for crit in norm_criteria:
            val = prof.feature_values[crit.feature_name]
            raw_vals[crit.feature_name] = val
            f_min = feat_mins[crit.feature_name]
            f_max = feat_maxs[crit.feature_name]

            # Min-Max feature scaling to [0, 1]
            if abs(f_max - f_min) < 1e-9:
                norm_f = 1.0  # All candidates have identical value
            else:
                if crit.direction == OptimizationDirection.HIGHER_IS_BETTER:
                    norm_f = (val - f_min) / (f_max - f_min)
                else:
                    norm_f = (f_max - val) / (f_max - f_min)

            contrib = crit.weight * norm_f * 100.0  # Scale to 100
            contributions[crit.feature_name] = round(contrib, 2)
            composite += contrib

            # Uncertainty propagation
            feat_se = prof.feature_uncertainties.get(crit.feature_name, 0.0)
            if abs(f_max - f_min) > 1e-9:
                norm_se = feat_se / (f_max - f_min)
                var_components += (crit.weight * norm_se * 100.0) ** 2

        uncert_score = round(float(np.sqrt(var_components)), 2)

        # Recommendation categorization
        if prof.has_flagged_data:
            rec = RecommendationCategory.REQUIRES_DATA_REVIEW
            expl = f"Composite score {composite:.1f}/100, but one or more measurements are flagged for data quality."
        elif uncert_score > 15.0:
            rec = RecommendationCategory.PROMISING_UNCERTAIN
            expl = f"Composite score {composite:.1f}/100, but high experimental replicate uncertainty (SEM ±{uncert_score:.1f})."
        else:
            rec = RecommendationCategory.STRONGER_OBSERVED
            expl = f"Prioritized for further evaluation based on configured criteria (score {composite:.1f}/100, ±{uncert_score:.1f})."

        scored_candidates.append(
            PrioritizationCandidateScore(
                candidate_id=cand_id,
                candidate_name=prof.candidate_name,
                composite_score=round(composite, 2),
                recommendation=rec,
                rank=None,  # Assigned after sorting
                feature_contributions=contributions,
                raw_feature_values=raw_vals,
                uncertainty_score=uncert_score,
                missing_features=[],
                evidence_breakdown=prof.evidence_items,
                explanation=expl,
                is_eligible=True,
            )
        )

    # Sort scored candidates with non-None composite score in descending order
    ranked_eligible = [s for s in scored_candidates if s.composite_score is not None]
    ranked_eligible.sort(key=lambda s: s.composite_score, reverse=True)  # type: ignore

    for rank_idx, cand in enumerate(ranked_eligible, start=1):
        cand.rank = rank_idx

    unranked = [s for s in scored_candidates if s.composite_score is None]
    return ranked_eligible + unranked
