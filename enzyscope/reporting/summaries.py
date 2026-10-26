"""
Reproducible scientific audit report generation.
Produces structured Markdown and dictionary summaries with cryptographic provenance.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import pandas as pd
from pydantic import BaseModel, Field

from enzyscope.config import settings
from enzyscope.domain.entities import (
    AssayDefinition,
    EnzymeCandidate,
    ExperimentalObservation,
    PrioritizationCandidateScore,
    ReplicateSummary,
    Variant,
)
from enzyscope.statistics.comparisons import ComparisonResult


class AuditReport(BaseModel):
    title: str = "EnzyScope Scientific Screening & Candidate Prioritization Report"
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    software_version: str = settings.APP_VERSION
    dataset_checksum: str
    total_candidates: int
    total_variants: int
    total_observations: int
    excluded_observations: int
    markdown_content: str
    structured_summary: Dict[str, Any] = Field(default_factory=dict)


def generate_full_markdown_report(
    dataset_checksum: str,
    candidates: List[EnzymeCandidate],
    variants: List[Variant],
    assays: List[AssayDefinition],
    observations: List[ExperimentalObservation],
    replicate_summaries: List[ReplicateSummary],
    prioritization_scores: List[PrioritizationCandidateScore],
    comparisons: Optional[List[ComparisonResult]] = None,
    config_summary: Optional[Dict[str, Any]] = None,
) -> AuditReport:
    """
    Generates a full 16-section reproducible scientific audit report.
    Traceable to exact inputs, software version, and configuration.
    """
    timestamp_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    total_obs = len(observations)
    excluded_obs = sum(1 for o in observations if o.is_excluded)
    valid_obs = total_obs - excluded_obs

    md = []
    md.append(f"# {settings.APP_NAME} — Scientific Audit & Candidate Prioritization Report")
    md.append(f"**Generated:** {timestamp_str} | **Software Version:** v{settings.APP_VERSION} | **Dataset SHA-256:** `{dataset_checksum}`\n")
    md.append("---\n")

    # Section 1: Executive Summary
    md.append("## 1. Executive Summary")
    top_candidates = [s for s in prioritization_scores if s.rank is not None and s.rank <= 3]
    if top_candidates:
        top_str = ", ".join(f"**{c.candidate_name}** (#{c.rank}, Score {c.composite_score:.1f})" for c in top_candidates)
        md.append(f"This report evaluates **{len(candidates)}** enzyme candidates across **{len(assays)}** assay protocols. "
                  f"Top-prioritized candidates identified for follow-up testing are: {top_str}. "
                  f"Evaluations are evidence-based, incorporate replicate uncertainties, and strictly avoid imputing missing measurements.\n")
    else:
        md.append(f"Evaluated {len(candidates)} enzyme candidates and {total_obs} observations. No candidates met full ranking criteria.\n")

    # Section 2: Dataset Provenance
    md.append("## 2. Dataset Provenance")
    md.append(f"- **Total Registered Candidates:** {len(candidates)}")
    md.append(f"- **Total Engineered Variants:** {len(variants)}")
    md.append(f"- **Total Experimental Observations:** {total_obs} (Valid: {valid_obs}, Excluded: {excluded_obs})")
    md.append(f"- **Cryptographic Dataset Checksum:** `{dataset_checksum}` (Deterministic SHA-256 over observation IDs and values)\n")

    # Section 3: Data Quality Summary
    md.append("## 3. Data Quality Summary")
    flagged_obs = [o for o in observations if o.validation_status.value == "valid_flagged"]
    md.append(f"- **Accepted Observations:** {sum(1 for o in observations if o.validation_status.value == 'valid_accepted')}")
    md.append(f"- **Flagged Observations:** {len(flagged_obs)}")
    md.append(f"- **Excluded Observations:** {excluded_obs}")
    if flagged_obs:
        md.append("\n**Flagged Observation Samples:**")
        for fo in flagged_obs[:5]:
            flags = "; ".join(fo.validation_flags) if fo.validation_flags else "Flagged"
            md.append(f"  - `{fo.id}` (Sample {fo.sample_id}, Batch {fo.batch_id}): {flags}")
    md.append("")

    # Section 4: Assay Definitions and Units
    md.append("## 4. Assay Definitions and Units")
    for a in assays:
        md.append(f"- **{a.name}** (`{a.id}`): Measurement Type = `{a.measurement_type.value}`, Units = `{a.measurement_units}`, Direction = `{a.desirable_direction.value}`, Default Normalization = `{a.default_normalization.value}`")
    md.append("")

    # Section 5: Inclusion and Exclusion Criteria
    md.append("## 5. Inclusion and Exclusion Criteria")
    md.append("- Observations flagged as `is_excluded` are omitted from replicate statistics and statistical comparisons.")
    md.append("- Non-finite measurements (NaN/Inf) and unparseable values are rejected at ingestion.")
    md.append("- Candidates with missing required experimental assays are not imputed with zero; they receive `INSUFFICIENT_EVIDENCE` status.\n")

    # Section 6: Statistical Methods
    md.append("## 6. Statistical Methods")
    md.append("- **Replicate Statistics:** Sample mean, median, sample standard deviation (ddof=1), standard error of the mean (SEM), and two-tailed Student's t 95% confidence intervals.")
    md.append("- **Coefficient of Variation (CV):** Evaluated strictly for positive ratio-scale data; flagged unreliable if mean is near-zero (<= 1e-6).")
    md.append("- **Comparisons:** Welch's unequal-variance t-test and Mann-Whitney U test, accompanied by Cohen's d and Cliff's delta effect sizes.")
    md.append("- **Multiple Testing:** Monotonic Benjamini-Hochberg False Discovery Rate (FDR) and Bonferroni corrections.")
    md.append("- **Outlier Diagnostics:** Non-destructive Tukey IQR (1.5x) and Modified Z-Score (median absolute deviation threshold 3.5).\n")

    # Section 7: Candidate-Level Summaries
    md.append("## 7. Candidate-Level Replicate Summaries")
    if replicate_summaries:
        md.append("| Candidate / Sample | Assay | Batch | Replicates | Mean ± SEM | 95% CI | CV (%) |")
        md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for s in replicate_summaries[:15]:
            cv_text = f"{s.cv * 100.0:.1f}%" if s.cv is not None and s.cv_is_reliable else "N/A"
            ci_text = f"[{s.ci_95_lower:.2f}, {s.ci_95_upper:.2f}]" if s.ci_95_lower is not None else "N/A"
            md.append(f"| {s.candidate_id or s.sample_id} | {s.assay_id} | {s.batch_id} | {s.n_observations} | {s.mean:.3f} ± {s.std_error:.3f} | {ci_text} | {cv_text} |")
    else:
        md.append("No replicate summaries available.")
    md.append("")

    # Section 8: Variant Comparisons
    md.append("## 8. Variant Comparisons")
    if variants:
        for v in variants:
            md.append(f"- **Variant `{v.variant_label}`** (`{v.id}`) -> Parent `{v.parent_candidate_id}`: Mutation = `{v.mutation_description}` (Coordinate system: {v.mutation_coordinate_system})")
    else:
        md.append("No variants registered.")
    md.append("")

    # Section 9: Sequence Analysis Results
    md.append("## 9. Sequence Analysis Results")
    for c in candidates[:10]:
        md.append(f"- **{c.name}** (`{c.id}`): Length = {c.sequence_length} aa, SHA-256 = `{c.sequence_checksum[:12]}...`")
    md.append("")

    # Section 10: Structural Results
    md.append("## 10. Structural Analysis Results")
    md.append("Structure parser is available for local PDB files with C-alpha coordinate validation. No structure files were attached to this automated execution run.\n")

    # Section 11: Prioritization Methodology & Ranking
    md.append("## 11. Candidate Prioritization Results")
    if prioritization_scores:
        md.append("| Rank | Candidate | Composite Score | Recommendation | Uncertainty (SEM) | Status |")
        md.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for sc in prioritization_scores:
            rank_str = f"#{sc.rank}" if sc.rank else "—"
            score_str = f"{sc.composite_score:.1f}/100" if sc.composite_score is not None else "N/A"
            md.append(f"| {rank_str} | **{sc.candidate_name}** | {score_str} | {sc.recommendation.value} | ±{sc.uncertainty_score:.1f} | {'Eligible' if sc.is_eligible else 'Excluded'} |")
    md.append("")

    # Section 12: Uncertainty and Missing Evidence
    md.append("## 12. Uncertainty and Missing Evidence")
    unranked = [s for s in prioritization_scores if s.composite_score is None]
    if unranked:
        for u in unranked:
            md.append(f"- **{u.candidate_name}**: {u.explanation}")
    else:
        md.append("All candidates had complete data for configured criteria.")
    md.append("")

    # Section 13: Limitations
    md.append("## 13. Scientific Limitations")
    md.append("- High composite score indicates promising performance under tested in vitro conditions only; it does not constitute clinical, industrial, or wet-lab validated viability.")
    md.append("- Cross-batch comparisons should be validated with co-assayed reference controls.")
    md.append("- Theoretical sequence descriptors are computational approximations, not experimental measurements.\n")

    # Section 14: Software and Configuration Details
    md.append("## 14. Software and Environment Configuration")
    md.append(f"- Platform: Python, Streamlit, SciPy, statsmodels, Biopython, SQLAlchemy, SQLite WAL mode.")
    md.append(f"- App Version: {settings.APP_VERSION}")
    if config_summary:
        md.append(f"- Prioritization Configuration: `{config_summary}`")
    md.append("")

    # Section 15: Reproducibility Information
    md.append("## 15. Reproducibility Statement")
    md.append(f"Given the identical dataset checksum (`{dataset_checksum}`) and configuration parameters, "
              f"all deterministic calculations in this report are mathematically reproducible.\n")

    # Section 16: Recommended Follow-Up Questions
    md.append("## 16. Recommended Follow-Up Questions")
    md.append("1. Have top-ranked candidates been co-assayed in the same experimental plate as the parental wild-type?")
    md.append("2. Does the enzyme exhibit stability under preparative reaction solvent and temperature conditions?")
    md.append("3. Are candidate performance differences statistically distinguishable after multiple testing correction?")

    content = "\n".join(md)

    return AuditReport(
        dataset_checksum=dataset_checksum,
        total_candidates=len(candidates),
        total_variants=len(variants),
        total_observations=total_obs,
        excluded_observations=excluded_obs,
        markdown_content=content,
        structured_summary={
            "top_candidates": [c.candidate_id for c in top_candidates],
            "total_candidates": len(candidates),
            "total_observations": total_obs,
            "generated_at": timestamp_str,
        },
    )
