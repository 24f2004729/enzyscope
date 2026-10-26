"""
Ingestion module for tabular experimental datasets.
"""

from enzyscope.ingestion.column_mapping import (
    ColumnMapping,
    infer_column_mapping,
)
from enzyscope.ingestion.provenance import (
    IngestionProvenance,
    compute_file_sha256,
)
from enzyscope.ingestion.readers import (
    parse_full_table,
    read_tabular_preview,
)
from enzyscope.ingestion.validation import (
    IngestionResult,
    RowValidationIssue,
    ValidationReport,
    validate_and_transform_table,
)

__all__ = [
    "ColumnMapping",
    "infer_column_mapping",
    "IngestionProvenance",
    "compute_file_sha256",
    "parse_full_table",
    "read_tabular_preview",
    "IngestionResult",
    "RowValidationIssue",
    "ValidationReport",
    "validate_and_transform_table",
]
