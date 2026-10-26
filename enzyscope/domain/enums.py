"""
Domain enumerations for EnzyScope.
Defines controlled vocabularies for assay semantics, replicate structures,
control definitions, validation states, and optimization targets.
"""

from enum import Enum


class MeasurementType(str, Enum):
    INITIAL_VELOCITY = "initial_velocity"
    THERMOSTABILITY_TM = "thermostability_tm"
    CONVERSION_PERCENT = "conversion_percent"
    ABSORBANCE_405 = "absorbance_405"
    FLUORESCENCE = "fluorescence"
    ENANTIOMERIC_EXCESS = "enantiomeric_excess"
    HALF_LIFE_MINUTES = "half_life_minutes"
    CUSTOM = "custom"


class OptimizationDirection(str, Enum):
    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"
    TARGET_RANGE = "target_range"


class NormalizationMethod(str, Enum):
    RAW = "raw"
    BLANK_SUBTRACTED = "blank_subtracted"
    FOLD_CHANGE_CONTROL = "fold_change_control"
    PERCENT_OF_CONTROL = "percent_of_control"
    Z_SCORE = "z_score"


class ControlRole(str, Enum):
    SAMPLE = "sample"
    BLANK = "blank"
    NEGATIVE_CONTROL = "negative_control"
    POSITIVE_CONTROL = "positive_control"
    REFERENCE_CANDIDATE = "reference_candidate"
    BACKGROUND = "background"


class ReplicateType(str, Enum):
    TECHNICAL = "technical"
    BIOLOGICAL = "biological"
    UNSPECIFIED = "unspecified"


class ReplicateSemantics(str, Enum):
    TECHNICAL_ONLY = "technical_only"
    BIOLOGICAL_AND_TECHNICAL = "biological_and_technical"
    INDEPENDENT_BIOLOGICAL = "independent_biological"


class ValidationStatus(str, Enum):
    VALID_ACCEPTED = "valid_accepted"
    VALID_FLAGGED = "valid_flagged"
    INVALID_REJECTED = "invalid_rejected"


class RecommendationCategory(str, Enum):
    STRONGER_OBSERVED = "Stronger observed performance under selected assay"
    PROMISING_UNCERTAIN = "Promising but uncertain"
    INSUFFICIENT_EVIDENCE = "Insufficient comparable evidence"
    REQUIRES_DATA_REVIEW = "Requires data-quality review"
    NOT_EVALUATED = "Candidate not evaluated"


class EvidenceType(str, Enum):
    DIRECT_EXPERIMENTAL = "direct_experimental"
    DERIVED_STATISTICAL = "derived_statistical"
    SEQUENCE_DERIVED = "sequence_derived"
    STRUCTURE_DERIVED = "structure_derived"
    MODEL_PREDICTION = "model_prediction"
    EXPERT_ASSUMPTION = "expert_assumption"
    MISSING_UNKNOWN = "missing_unknown"
