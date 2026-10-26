"""
Explainability generator for candidate prioritization decisions.
Translates mathematical score attributions into clear, researcher-readable summaries.
"""

from typing import List
from enzyscope.domain.entities import PrioritizationCandidateScore


def generate_candidate_explanation(score: PrioritizationCandidateScore) -> str:
    """
    Generates a scientific justification text explaining the score,
    identifying top contributing features, and highlighting caveats.
    """
    if score.composite_score is None:
        if score.exclusion_reasons:
            return f"**Status:** Excluded from evaluation.\n**Reasons:** {', '.join(score.exclusion_reasons)}"
        elif score.missing_features:
            return (
                f"**Status:** Insufficient evidence.\n"
                f"**Missing features:** {', '.join(score.missing_features)}.\n"
                f"*Note: EnzyScope strictly adheres to scientific integrity and does not impute zero for missing assays.*"
            )
        return "No evaluation possible."

    lines = [
        f"### Prioritization Audit: {score.candidate_name} ({score.candidate_id})",
        f"- **Rank:** #{score.rank} with Composite Score **{score.composite_score:.1f}/100**",
        f"- **Recommendation Category:** {score.recommendation.value}",
        f"- **Replicate Uncertainty (SEM):** ±{score.uncertainty_score:.1f} score points",
        "",
        "#### Feature Contributions to Composite Score:",
    ]

    for feat, contrib in sorted(score.feature_contributions.items(), key=lambda kv: kv[1], reverse=True):
        raw_val = score.raw_feature_values.get(feat, "N/A")
        lines.append(f"- **{feat}**: +{contrib:.1f} pts (Observed Value: {raw_val})")

    lines.append("")
    lines.append(f"**Conclusion:** {score.explanation}")

    return "\n".join(lines)
