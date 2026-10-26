"""
Data and report export functions.
Safely formats and serializes results to CSV, JSON, and Markdown files with formula injection protection.
"""

import json
from pathlib import Path
from typing import List
import pandas as pd

from enzyscope.config import settings
from enzyscope.domain.entities import (
    EnzymeCandidate,
    ExperimentalObservation,
    PrioritizationCandidateScore,
    ReplicateSummary,
)
from enzyscope.security.file_safety import sanitize_cell_for_formula_injection


def export_candidates_to_csv(candidates: List[EnzymeCandidate], dest_path: Path) -> Path:
    """Exports candidates to CSV with formula injection sanitization."""
    rows = []
    for c in candidates:
        rows.append({
            "id": sanitize_cell_for_formula_injection(c.id),
            "name": sanitize_cell_for_formula_injection(c.name),
            "organism": sanitize_cell_for_formula_injection(c.organism or ""),
            "sequence_length": c.sequence_length,
            "sequence_checksum": c.sequence_checksum,
            "sequence": c.sequence,
            "notes": sanitize_cell_for_formula_injection(c.notes or ""),
            "is_demo": c.is_demo,
        })
    df = pd.DataFrame(rows)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest_path, index=False)
    return dest_path


def export_replicate_summaries_to_csv(summaries: List[ReplicateSummary], dest_path: Path) -> Path:
    """Exports replicate summaries to CSV."""
    rows = []
    for s in summaries:
        rows.append({
            "sample_id": sanitize_cell_for_formula_injection(s.sample_id),
            "candidate_id": sanitize_cell_for_formula_injection(s.candidate_id or ""),
            "variant_id": sanitize_cell_for_formula_injection(s.variant_id or ""),
            "assay_id": sanitize_cell_for_formula_injection(s.assay_id),
            "batch_id": sanitize_cell_for_formula_injection(s.batch_id),
            "replicate_type": s.replicate_type.value,
            "n_observations": s.n_observations,
            "mean": s.mean,
            "median": s.median,
            "std_dev": s.std_dev,
            "std_error": s.std_error,
            "ci_95_lower": s.ci_95_lower,
            "ci_95_upper": s.ci_95_upper,
            "cv": s.cv,
            "cv_is_reliable": s.cv_is_reliable,
            "units": s.units,
        })
    df = pd.DataFrame(rows)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest_path, index=False)
    return dest_path


def export_prioritization_to_csv(scores: List[PrioritizationCandidateScore], dest_path: Path) -> Path:
    """Exports candidate prioritization scores to CSV."""
    rows = []
    for s in scores:
        rows.append({
            "rank": s.rank if s.rank is not None else "",
            "candidate_id": sanitize_cell_for_formula_injection(s.candidate_id),
            "candidate_name": sanitize_cell_for_formula_injection(s.candidate_name),
            "composite_score": s.composite_score if s.composite_score is not None else "",
            "recommendation": s.recommendation.value,
            "uncertainty_score": s.uncertainty_score,
            "missing_features": "; ".join(s.missing_features),
            "explanation": sanitize_cell_for_formula_injection(s.explanation),
        })
    df = pd.DataFrame(rows)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest_path, index=False)
    return dest_path
