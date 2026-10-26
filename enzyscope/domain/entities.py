"""
Pydantic domain entities for EnzyScope.
Enforces strict scientific validation, immutability where appropriate,
and SHA-256 provenance tracking.
"""

from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from enzyscope.domain.enums import (
    ControlRole,
    EvidenceType,
    MeasurementType,
    NormalizationMethod,
    OptimizationDirection,
    RecommendationCategory,
    ReplicateSemantics,
    ReplicateType,
    ValidationStatus,
)


def compute_sha256(content: str) -> str:
    """Computes SHA-256 hex digest for normalized string."""
    return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()


class EnzymeCandidate(BaseModel):
    """Enzyme candidate representing a wild-type or parental protein."""
    id: str = Field(..., description="Stable unique identifier e.g. CAN-001")
    name: str = Field(..., description="Human-readable candidate label")
    sequence_id: Optional[str] = Field(None, description="FASTA accession or internal sequence ID")
    organism: Optional[str] = Field(None, description="Source organism, if confirmed")
    sequence: str = Field(..., min_length=1, description="Canonical amino-acid sequence")
    sequence_checksum: str = Field("", description="SHA-256 digest of uppercase sequence")
    sequence_length: int = Field(0, description="Residue count")
    annotations: Dict[str, Any] = Field(default_factory=dict)
    evidence_references: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provenance: Dict[str, Any] = Field(default_factory=dict)
    notes: Optional[str] = None
    is_demo: bool = Field(False, description="True if synthetic/demonstration entity")

    @model_validator(mode="before")
    @classmethod
    def process_sequence(cls, values: Any) -> Any:
        if isinstance(values, dict):
            raw_seq = values.get("sequence", "")
            if isinstance(raw_seq, str) and raw_seq.strip():
                clean_seq = "".join(raw_seq.split()).upper()
                values["sequence"] = clean_seq
                values["sequence_checksum"] = compute_sha256(clean_seq)
                values["sequence_length"] = len(clean_seq)
        return values


class Variant(BaseModel):
    """Engineered variant or natural mutant derived from a candidate."""
    id: str = Field(..., description="Stable unique identifier e.g. VAR-001")
    parent_candidate_id: str = Field(..., description="Foreign key to parent candidate")
    variant_label: str = Field(..., description="Descriptive label e.g. E166A")
    reference_sequence: str = Field(..., description="Parent sequence at time of creation")
    variant_sequence: str = Field(..., description="Variant sequence")
    mutation_description: str = Field(..., description="Human or HGVS-style mutation description")
    mutation_coordinate_system: str = Field("1-based biological", description="Coordinate reference system")
    sequence_checksum: str = Field("", description="SHA-256 of variant sequence")
    evidence_source: str = Field("computational_design", description="Source of variant")
    provenance: Dict[str, Any] = Field(default_factory=dict)
    is_demo: bool = False

    @model_validator(mode="before")
    @classmethod
    def process_variant_seq(cls, values: Any) -> Any:
        if isinstance(values, dict):
            raw_seq = values.get("variant_sequence", "")
            if isinstance(raw_seq, str) and raw_seq.strip():
                clean_seq = "".join(raw_seq.split()).upper()
                values["variant_sequence"] = clean_seq
                values["sequence_checksum"] = compute_sha256(clean_seq)
        return values


class AssayDefinition(BaseModel):
    """Experimental assay protocol specification and validity criteria."""
    id: str = Field(..., description="Unique assay identifier e.g. ASSAY-HYD-01")
    name: str = Field(..., description="Name of assay protocol")
    measurement_type: MeasurementType = MeasurementType.INITIAL_VELOCITY
    measurement_units: str = Field(..., description="Measurement units e.g. umol/min/mg")
    desirable_direction: OptimizationDirection = OptimizationDirection.HIGHER_IS_BETTER
    target_min: Optional[float] = None
    target_max: Optional[float] = None
    default_normalization: NormalizationMethod = NormalizationMethod.RAW
    control_definitions: Dict[str, Any] = Field(default_factory=dict)
    replicate_semantics: ReplicateSemantics = ReplicateSemantics.BIOLOGICAL_AND_TECHNICAL
    validity_criteria: Dict[str, Any] = Field(
        default_factory=lambda: {"max_blank_signal": 0.05, "min_signal_to_noise": 3.0, "max_control_cv": 0.25}
    )
    methodology_reference: Optional[str] = None
    version: str = "1.0"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExperimentalObservation(BaseModel):
    """Atomic experimental measurement record with full lineage."""
    id: str = Field(..., description="Observation ID e.g. OBS-00001")
    candidate_id: Optional[str] = None
    variant_id: Optional[str] = None
    assay_id: str = Field(..., description="Assay definition reference")
    batch_id: str = Field(..., description="Experimental run or plate batch ID")
    sample_id: str = Field(..., description="Sample tube or well identifier")
    replicate_id: str = Field("rep_1", description="Replicate identifier")
    replicate_type: ReplicateType = ReplicateType.TECHNICAL
    raw_measurement: float = Field(..., description="Raw instrument or calculated reading")
    original_units: str = Field(..., description="Units of raw reading")
    normalized_measurement: Optional[float] = None
    normalized_units: Optional[str] = None
    normalization_method: Optional[str] = None
    timestamp: Optional[datetime] = None
    control_role: ControlRole = ControlRole.SAMPLE
    source_file: Optional[str] = None
    source_row: Optional[int] = None
    validation_status: ValidationStatus = ValidationStatus.VALID_ACCEPTED
    validation_flags: List[str] = Field(default_factory=list)
    is_excluded: bool = False
    exclusion_reason: Optional[str] = None
    provenance_metadata: Dict[str, Any] = Field(default_factory=dict)
    is_demo: bool = False


class ReplicateSummary(BaseModel):
    """Statistical summary of replicate measurements for a sample."""
    sample_id: str
    candidate_id: Optional[str]
    variant_id: Optional[str]
    assay_id: str
    batch_id: str
    replicate_type: ReplicateType
    n_observations: int
    mean: float
    median: float
    std_dev: float
    std_error: float
    ci_95_lower: Optional[float]
    ci_95_upper: Optional[float]
    min_value: float
    max_value: float
    cv: Optional[float]  # None if mean ~ 0 or invalid
    cv_is_reliable: bool = True
    outlier_count: int = 0
    units: str


class PrioritizationCandidateScore(BaseModel):
    """Explainable prioritization breakdown for an evaluated candidate."""
    candidate_id: str
    candidate_name: str
    variant_id: Optional[str] = None
    composite_score: Optional[float] = None
    recommendation: RecommendationCategory
    rank: Optional[int] = None
    feature_contributions: Dict[str, float] = Field(default_factory=dict)
    raw_feature_values: Dict[str, Any] = Field(default_factory=dict)
    uncertainty_score: float = 0.0
    missing_features: List[str] = Field(default_factory=list)
    evidence_breakdown: Dict[EvidenceType, List[str]] = Field(default_factory=dict)
    explanation: str
    is_eligible: bool = True
    exclusion_reasons: List[str] = Field(default_factory=list)


class AnalysisRun(BaseModel):
    """Auditable log of an execution run and configuration."""
    id: str = Field(..., description="Unique run identifier e.g. RUN-2026-001")
    name: str = Field(..., description="Human descriptive run title")
    software_version: str = "1.0.0"
    configuration: Dict[str, Any] = Field(default_factory=dict)
    dataset_checksum: str = Field(..., description="SHA-256 hash of dataset at run time")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    included_observation_count: int = 0
    excluded_observation_count: int = 0
    exclusion_reasons: Dict[str, int] = Field(default_factory=dict)
    results_summary: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
