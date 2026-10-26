"""
Supervised machine learning dataset preparation and leakage-free splitting.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from sklearn.model_selection import GroupKFold, KFold

from enzyscope.domain.entities import EnzymeCandidate, ExperimentalObservation
from enzyscope.sequences.descriptors import calculate_sequence_descriptors


class ModelDataset(BaseModel):
    feature_names: List[str]
    candidate_ids: List[str]
    group_ids: List[str]
    X: List[List[float]]
    y: List[float]
    target_assay_id: str
    target_units: str


def prepare_sequence_activity_dataset(
    candidates: List[EnzymeCandidate],
    observations: List[ExperimentalObservation],
    target_assay_id: str,
) -> Optional[ModelDataset]:
    """
    Extracts sequence descriptors as features (X) and mean measured assay activity as target (y).
    Groups by candidate_id to prevent replicate leakage across folds.
    """
    # 1. Calculate candidate-level mean target
    cand_obs = [
        o for o in observations
        if o.assay_id == target_assay_id and not o.is_excluded and o.candidate_id
    ]
    if not cand_obs:
        return None

    by_cand: Dict[str, List[float]] = {}
    units = cand_obs[0].normalized_units or cand_obs[0].original_units
    for o in cand_obs:
        val = o.normalized_measurement if o.normalized_measurement is not None else o.raw_measurement
        by_cand.setdefault(o.candidate_id, []).append(val)

    cand_map = {c.id: c for c in candidates}
    c_ids: List[str] = []
    groups: List[str] = []
    X_list: List[List[float]] = []
    y_list: List[float] = []

    feature_names = [
        "length", "mw_da", "pi", "charge_ph74", "gravy", "aromaticity",
        "freq_A", "freq_C", "freq_D", "freq_E", "freq_F", "freq_G",
        "freq_H", "freq_I", "freq_K", "freq_L", "freq_M", "freq_N",
        "freq_P", "freq_Q", "freq_R", "freq_S", "freq_T", "freq_V",
        "freq_W", "freq_Y"
    ]

    for cid, vals in by_cand.items():
        if cid not in cand_map:
            continue
        cand = cand_map[cid]
        if not cand.sequence:
            continue

        desc = calculate_sequence_descriptors(cand.sequence)
        row = [
            float(desc.length),
            desc.molecular_weight_da,
            desc.theoretical_pi,
            desc.charge_at_ph74,
            desc.gravy_hydropathy,
            desc.aromaticity,
        ]
        # Append 20 amino acid frequencies
        for aa in "ACDEFGHIKLMNPQRSTVWY":
            row.append(desc.residue_frequencies.get(aa, 0.0))

        X_list.append(row)
        y_list.append(float(np.mean(vals)))
        c_ids.append(cid)
        # Group by organism or parent sequence checksum to prevent homology leakage
        groups.append(cand.organism or cand.sequence_checksum[:8])

    if len(X_list) < 5:
        return None

    return ModelDataset(
        feature_names=feature_names,
        candidate_ids=c_ids,
        group_ids=groups,
        X=X_list,
        y=y_list,
        target_assay_id=target_assay_id,
        target_units=units,
    )
