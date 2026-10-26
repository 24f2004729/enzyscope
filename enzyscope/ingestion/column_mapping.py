"""
Column mapping and schema harmonization for experimental assay data.
Maps arbitrary user CSV columns to canonical EnzyScope fields.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

CANONICAL_FIELDS = {
    "sample_id": ["sample", "sample_id", "well", "sample_name", "tube"],
    "raw_measurement": ["measurement", "value", "raw_measurement", "activity", "rate", "od405", "signal", "reading"],
    "candidate_id": ["candidate", "candidate_id", "enzyme", "enzyme_id", "construct", "wt_id"],
    "variant_id": ["variant", "variant_id", "mutation", "mutant"],
    "assay_id": ["assay", "assay_id", "protocol", "assay_name"],
    "units": ["unit", "units", "original_units", "measurement_units"],
    "batch_id": ["batch", "batch_id", "plate", "run", "plate_id", "run_id"],
    "replicate_id": ["replicate", "replicate_id", "rep", "technical_rep", "well_id"],
    "replicate_type": ["replicate_type", "rep_type"],
    "control_role": ["control", "control_role", "role", "sample_type", "is_control"],
}


class ColumnMapping(BaseModel):
    """Configuration mapping source CSV columns to domain fields."""
    sample_id: str
    raw_measurement: str
    assay_id: Optional[str] = None
    default_assay_id: Optional[str] = None
    units: Optional[str] = None
    default_units: Optional[str] = None
    candidate_id: Optional[str] = None
    variant_id: Optional[str] = None
    batch_id: Optional[str] = None
    default_batch_id: str = "BATCH-01"
    replicate_id: Optional[str] = None
    default_replicate_id: str = "rep_1"
    control_role: Optional[str] = None
    default_control_role: str = "sample"
    replicate_type: Optional[str] = None
    default_replicate_type: str = "technical"


def infer_column_mapping(columns: List[str]) -> Dict[str, Optional[str]]:
    """Heuristically infers the best matching CSV column for each canonical field."""
    lowered = {col.lower().strip().replace(" ", "_").replace("-", "_"): col for col in columns}
    mapping: Dict[str, Optional[str]] = {}

    for canonical, synonyms in CANONICAL_FIELDS.items():
        matched_col = None
        for syn in synonyms:
            if syn in lowered:
                matched_col = lowered[syn]
                break
        if not matched_col:
            # Check substring matches
            for lowered_col, original in lowered.items():
                if any(syn in lowered_col for syn in synonyms):
                    matched_col = original
                    break
        mapping[canonical] = matched_col

    return mapping
