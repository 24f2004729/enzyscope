"""
EnzyScope domain module.
Contains core business entities, scientific enumerations, and custom domain exceptions.
"""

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
from enzyscope.domain.entities import (
    AnalysisRun,
    AssayDefinition,
    EnzymeCandidate,
    ExperimentalObservation,
    PrioritizationCandidateScore,
    ReplicateSummary,
    Variant,
    compute_sha256,
)
from enzyscope.domain.exceptions import (
    ConfoundedBatchError,
    EnzyScopeException,
    FailedControlsError,
    IncomparableAssaysError,
    IncompatibleUnitsError,
    InsufficientReplicatesError,
    InvalidSequenceError,
    MutationAnnotationMismatchError,
    SecurityValidationError,
)

__all__ = [
    "ControlRole",
    "EvidenceType",
    "MeasurementType",
    "NormalizationMethod",
    "OptimizationDirection",
    "RecommendationCategory",
    "ReplicateSemantics",
    "ReplicateType",
    "ValidationStatus",
    "AnalysisRun",
    "AssayDefinition",
    "EnzymeCandidate",
    "ExperimentalObservation",
    "PrioritizationCandidateScore",
    "ReplicateSummary",
    "Variant",
    "compute_sha256",
    "ConfoundedBatchError",
    "EnzyScopeException",
    "FailedControlsError",
    "IncomparableAssaysError",
    "IncompatibleUnitsError",
    "InsufficientReplicatesError",
    "InvalidSequenceError",
    "MutationAnnotationMismatchError",
    "SecurityValidationError",
]
