"""
Evidence aggregation and categorization for candidate prioritization.
Explicitly separates direct experimental evidence, derived statistics,
sequence features, and missing features.
"""

from collections import defaultdict
from typing import Dict, List, Optional
import numpy as np
from pydantic import BaseModel, Field

from enzyscope.domain.entities import (
    AssayDefinition,
    EnzymeCandidate,
    ExperimentalObservation,
    ReplicateSummary,
    Variant,
)
from enzyscope.domain.enums import EvidenceType, ValidationStatus
from enzyscope.sequences.descriptors import SequenceDescriptors, calculate_sequence_descriptors


class CandidateEvidenceProfile(BaseModel):
    candidate_id: str
    candidate_name: str
    variant_id: Optional[str] = None
    is_eligible: bool = True
    exclusion_reasons: List[str] = Field(default_factory=list)
    has_flagged_data: bool = False
    evidence_items: Dict[EvidenceType, List[str]] = Field(default_factory=dict)
    feature_values: Dict[str, float] = Field(default_factory=dict)
    feature_uncertainties: Dict[str, float] = Field(default_factory=dict)
    missing_features: List[str] = Field(default_factory=list)


def build_candidate_evidence_profiles(
    candidates: List[EnzymeCandidate],
    observations: List[ExperimentalObservation],
    assays: List[AssayDefinition],
    required_assay_ids: Optional[List[str]] = None,
) -> Dict[str, CandidateEvidenceProfile]:
    """
    Builds structured, auditable evidence profiles for all candidates.
    Categorizes evidence by type and detects missing measurements.
    """
    profiles: Dict[str, CandidateEvidenceProfile] = {}
    assay_lookup = {a.id: a for a in assays}

    # Group observations by candidate_id
    obs_by_cand: Dict[str, List[ExperimentalObservation]] = defaultdict(list)
    for o in observations:
        if o.candidate_id:
            obs_by_cand[o.candidate_id].append(o)

    for cand in candidates:
        ev_items: Dict[EvidenceType, List[str]] = defaultdict(list)
        features: Dict[str, float] = {}
        uncertainties: Dict[str, float] = {}
        missing: List[str] = []
        exclusions: List[str] = []
        has_flagged = False

        # 1. Sequence features
        if cand.sequence:
            try:
                desc = calculate_sequence_descriptors(cand.sequence)
                features["seq_length"] = float(desc.length)
                features["seq_mw_da"] = desc.molecular_weight_da
                features["seq_pi"] = desc.theoretical_pi
                features["seq_gravy"] = desc.gravy_hydropathy
                ev_items[EvidenceType.SEQUENCE_DERIVED].append(
                    f"Sequence length: {desc.length} aa, MW: {desc.molecular_weight_da:.1f} Da, pI: {desc.theoretical_pi:.2f}"
                )
            except Exception as e:
                ev_items[EvidenceType.SEQUENCE_DERIVED].append(f"Sequence descriptor error: {str(e)}")

        # 2. Experimental measurements
        cand_obs = obs_by_cand.get(cand.id, [])
        if not cand_obs:
            ev_items[EvidenceType.MISSING_UNKNOWN].append("No experimental observations registered for candidate.")
            if required_assay_ids:
                missing.extend(required_assay_ids)
        else:
            # Group by assay
            by_assay: Dict[str, List[ExperimentalObservation]] = defaultdict(list)
            for o in cand_obs:
                by_assay[o.assay_id].append(o)
                if o.validation_status == ValidationStatus.VALID_FLAGGED or o.is_excluded:
                    has_flagged = True

            for assay_id, a_obs in by_assay.items():
                valid_obs = [o for o in a_obs if not o.is_excluded]
                if not valid_obs:
                    exclusions.append(f"All observations for assay '{assay_id}' are excluded.")
                    continue

                vals = [
                    o.normalized_measurement if o.normalized_measurement is not None else o.raw_measurement
                    for o in valid_obs
                ]
                n_rep = len(vals)
                mean_val = float(np.mean(vals))
                std_val = float(np.std(vals, ddof=1)) if n_rep > 1 else 0.0
                se_val = float(std_val / np.sqrt(n_rep)) if n_rep > 0 else 0.0

                assay_name = assay_lookup.get(assay_id).name if assay_id in assay_lookup else assay_id
                features[f"assay_{assay_id}"] = mean_val
                uncertainties[f"assay_{assay_id}"] = se_val

                ev_items[EvidenceType.DIRECT_EXPERIMENTAL].append(
                    f"{assay_name}: {n_rep} replicates, raw range [{min(vals):.3f}, {max(vals):.3f}]"
                )
                ev_items[EvidenceType.DERIVED_STATISTICAL].append(
                    f"{assay_name}: Mean = {mean_val:.4f} ± {se_val:.4f} (SEM, n={n_rep})"
                )

            # Check if any required assays are missing
            if required_assay_ids:
                for req in required_assay_ids:
                    if f"assay_{req}" not in features:
                        missing.append(req)

        is_eligible = len(exclusions) == 0

        profiles[cand.id] = CandidateEvidenceProfile(
            candidate_id=cand.id,
            candidate_name=cand.name,
            is_eligible=is_eligible,
            exclusion_reasons=exclusions,
            has_flagged_data=has_flagged,
            evidence_items=dict(ev_items),
            feature_values=features,
            feature_uncertainties=uncertainties,
            missing_features=missing,
        )

    return profiles
