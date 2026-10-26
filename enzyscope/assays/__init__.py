"""
Assay analysis module for replicate statistics, normalization, quality control,
and batch effect detection.
"""

from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.assays.normalization import (
    NormalizationResult,
    normalize_observations,
)
from enzyscope.assays.quality_control import (
    ControlQualityReport,
    OutlierDiagnostic,
    detect_outliers_iqr,
    detect_outliers_modified_zscore,
    validate_batch_controls,
)
from enzyscope.assays.replicate_analysis import (
    calculate_replicate_summary,
    summarize_all_replicates,
)
from enzyscope.assays.batch_analysis import (
    BatchEffectDiagnostic,
    evaluate_batch_effects,
)

__all__ = [
    "get_standard_assay_catalog",
    "NormalizationResult",
    "normalize_observations",
    "ControlQualityReport",
    "OutlierDiagnostic",
    "detect_outliers_iqr",
    "detect_outliers_modified_zscore",
    "validate_batch_controls",
    "calculate_replicate_summary",
    "summarize_all_replicates",
    "BatchEffectDiagnostic",
    "evaluate_batch_effects",
]
