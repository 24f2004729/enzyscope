"""
Scientific validation engine for imported tabular assay data.
Enforces multi-tier triage:
- Valid and accepted
- Valid but flagged for review
- Invalid and rejected
"""

import math
from typing import Any, Dict, List, Optional, Set, Tuple
import pandas as pd
from pydantic import BaseModel, Field

from enzyscope.domain.entities import ExperimentalObservation
from enzyscope.domain.enums import ControlRole, ReplicateType, ValidationStatus
from enzyscope.ingestion.column_mapping import ColumnMapping


class RowValidationIssue(BaseModel):
    row_index: int
    sample_id: Optional[str] = None
    column_name: Optional[str] = None
    issue_type: str
    severity: str  # "ERROR" (causes rejection) or "WARNING" (causes flagging)
    message: str


class ValidationReport(BaseModel):
    total_rows_inspected: int
    accepted_count: int
    flagged_count: int
    rejected_count: int
    issues: List[RowValidationIssue] = Field(default_factory=list)
    dataset_checksum: str = ""

    def summary_dict(self) -> Dict[str, Any]:
        return {
            "total_rows": self.total_rows_inspected,
            "accepted": self.accepted_count,
            "flagged": self.flagged_count,
            "rejected": self.rejected_count,
            "error_issues": sum(1 for i in self.issues if i.severity == "ERROR"),
            "warning_issues": sum(1 for i in self.issues if i.severity == "WARNING"),
        }


class IngestionResult(BaseModel):
    accepted_observations: List[ExperimentalObservation]
    flagged_observations: List[ExperimentalObservation]
    rejected_records: List[Dict[str, Any]]
    report: ValidationReport


def validate_and_transform_table(
    df: pd.DataFrame,
    mapping: ColumnMapping,
    source_filename: str = "upload.csv",
    known_candidate_ids: Optional[Set[str]] = None,
    known_assay_ids: Optional[Set[str]] = None,
    is_demo: bool = False,
) -> IngestionResult:
    """
    Validates every row of an imported table against scientific and data integrity rules.
    Does not drop invalid rows; stores them in rejected_records with specific reasons.
    """
    issues: List[RowValidationIssue] = []
    accepted: List[ExperimentalObservation] = []
    flagged: List[ExperimentalObservation] = []
    rejected: List[Dict[str, Any]] = []

    seen_replicates: Set[Tuple[str, str, str]] = set()  # (batch_id, sample_id, replicate_id)

    for idx, row in df.iterrows():
        row_num = int(idx) + 1  # 1-based row index for researcher readability
        row_dict = row.to_dict()
        row_errors: List[str] = []
        row_warnings: List[str] = []

        # 1. Sample ID check
        sample_id = None
        if mapping.sample_id in row and pd.notna(row[mapping.sample_id]):
            val = str(row[mapping.sample_id]).strip()
            if val:
                sample_id = val
        if not sample_id:
            row_errors.append("Missing required sample_id")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    column_name=mapping.sample_id,
                    issue_type="MISSING_SAMPLE_ID",
                    severity="ERROR",
                    message="Sample ID is empty or whitespace.",
                )
            )

        # 2. Raw measurement check
        raw_val = None
        if mapping.raw_measurement in row and pd.notna(row[mapping.raw_measurement]):
            try:
                parsed_val = float(row[mapping.raw_measurement])
                if math.isnan(parsed_val) or math.isinf(parsed_val):
                    row_errors.append("Measurement is non-finite (NaN or Inf)")
                else:
                    raw_val = parsed_val
            except (ValueError, TypeError):
                row_errors.append(f"Non-numeric measurement: '{row[mapping.raw_measurement]}'")
        else:
            row_errors.append("Missing required raw measurement value")

        if row_errors and any("measurement" in e.lower() for e in row_errors):
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name=mapping.raw_measurement,
                    issue_type="INVALID_MEASUREMENT",
                    severity="ERROR",
                    message="; ".join([e for e in row_errors if "measurement" in e.lower()]),
                )
            )

        # 3. Assay ID check
        assay_id = mapping.default_assay_id
        if mapping.assay_id and mapping.assay_id in row and pd.notna(row[mapping.assay_id]):
            val = str(row[mapping.assay_id]).strip()
            if val:
                assay_id = val
        if not assay_id:
            row_errors.append("Missing assay_id (no column match and no default provided)")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name=mapping.assay_id or "default_assay_id",
                    issue_type="MISSING_ASSAY_ID",
                    severity="ERROR",
                    message="Assay ID could not be determined.",
                )
            )
        elif known_assay_ids and assay_id not in known_assay_ids:
            row_warnings.append(f"Assay '{assay_id}' is not currently in the registered assay catalogue.")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name="assay_id",
                    issue_type="UNKNOWN_ASSAY",
                    severity="WARNING",
                    message=f"Assay ID '{assay_id}' not found in registry.",
                )
            )

        # 4. Units check
        units = mapping.default_units
        if mapping.units and mapping.units in row and pd.notna(row[mapping.units]):
            val = str(row[mapping.units]).strip()
            if val:
                units = val
        if not units:
            row_errors.append("Missing units (no column match and no default provided)")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name=mapping.units or "default_units",
                    issue_type="MISSING_UNITS",
                    severity="ERROR",
                    message="Units are missing. Measurements without physical units cannot be evaluated scientifically.",
                )
            )

        # 5. Batch ID
        batch_id = mapping.default_batch_id
        if mapping.batch_id and mapping.batch_id in row and pd.notna(row[mapping.batch_id]):
            val = str(row[mapping.batch_id]).strip()
            if val:
                batch_id = val

        # 6. Replicate ID
        replicate_id = mapping.default_replicate_id
        if mapping.replicate_id and mapping.replicate_id in row and pd.notna(row[mapping.replicate_id]):
            val = str(row[mapping.replicate_id]).strip()
            if val:
                replicate_id = val

        # Duplicate replicate check within batch
        if sample_id and batch_id and replicate_id:
            rep_key = (batch_id, sample_id, replicate_id)
            if rep_key in seen_replicates:
                row_errors.append(f"Duplicate observation for batch '{batch_id}', sample '{sample_id}', rep '{replicate_id}'")
                issues.append(
                    RowValidationIssue(
                        row_index=row_num,
                        sample_id=sample_id,
                        column_name=mapping.replicate_id or "replicate",
                        issue_type="DUPLICATE_REPLICATE",
                        severity="ERROR",
                        message=f"Duplicate replicate '{replicate_id}' for sample '{sample_id}' in batch '{batch_id}'.",
                    )
                )
            else:
                seen_replicates.add(rep_key)

        # 7. Candidate and Variant mapping
        candidate_id = None
        if mapping.candidate_id and mapping.candidate_id in row and pd.notna(row[mapping.candidate_id]):
            val = str(row[mapping.candidate_id]).strip()
            if val:
                candidate_id = val
        if candidate_id and known_candidate_ids and candidate_id not in known_candidate_ids:
            row_warnings.append(f"Candidate ID '{candidate_id}' not found in candidate registry.")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name=mapping.candidate_id,
                    issue_type="UNREGISTERED_CANDIDATE",
                    severity="WARNING",
                    message=f"Candidate '{candidate_id}' not found in registered candidates.",
                )
            )

        variant_id = None
        if mapping.variant_id and mapping.variant_id in row and pd.notna(row[mapping.variant_id]):
            val = str(row[mapping.variant_id]).strip()
            if val:
                variant_id = val

        # 8. Control role
        control_role = ControlRole.SAMPLE
        role_str = mapping.default_control_role
        if mapping.control_role and mapping.control_role in row and pd.notna(row[mapping.control_role]):
            role_str = str(row[mapping.control_role]).strip().lower()

        role_map = {
            "sample": ControlRole.SAMPLE,
            "blank": ControlRole.BLANK,
            "neg": ControlRole.NEGATIVE_CONTROL,
            "negative": ControlRole.NEGATIVE_CONTROL,
            "negative_control": ControlRole.NEGATIVE_CONTROL,
            "pos": ControlRole.POSITIVE_CONTROL,
            "positive": ControlRole.POSITIVE_CONTROL,
            "positive_control": ControlRole.POSITIVE_CONTROL,
            "ref": ControlRole.REFERENCE_CANDIDATE,
            "reference": ControlRole.REFERENCE_CANDIDATE,
            "reference_candidate": ControlRole.REFERENCE_CANDIDATE,
            "background": ControlRole.BACKGROUND,
        }
        if role_str in role_map:
            control_role = role_map[role_str]
        else:
            row_warnings.append(f"Unrecognized control role '{role_str}', defaulted to 'sample'")
            issues.append(
                RowValidationIssue(
                    row_index=row_num,
                    sample_id=sample_id,
                    column_name=mapping.control_role or "control_role",
                    issue_type="UNRECOGNIZED_CONTROL_ROLE",
                    severity="WARNING",
                    message=f"Role '{role_str}' mapped to SAMPLE.",
                )
            )

        # 9. Replicate type
        rep_type = ReplicateType.TECHNICAL
        rep_type_str = mapping.default_replicate_type.lower()
        if mapping.replicate_type and mapping.replicate_type in row and pd.notna(row[mapping.replicate_type]):
            rep_type_str = str(row[mapping.replicate_type]).strip().lower()
        if "bio" in rep_type_str:
            rep_type = ReplicateType.BIOLOGICAL

        # Triage row
        if row_errors:
            row_dict["_rejection_errors"] = row_errors
            row_dict["_source_row"] = row_num
            rejected.append(row_dict)
        else:
            obs_id = f"OBS-{batch_id}-{sample_id}-{replicate_id}".replace(" ", "_")
            val_status = ValidationStatus.VALID_FLAGGED if row_warnings else ValidationStatus.VALID_ACCEPTED

            obs = ExperimentalObservation(
                id=obs_id,
                candidate_id=candidate_id,
                variant_id=variant_id,
                assay_id=assay_id,
                batch_id=batch_id,
                sample_id=sample_id,
                replicate_id=replicate_id,
                replicate_type=rep_type,
                raw_measurement=raw_val,  # type: ignore
                original_units=units,     # type: ignore
                control_role=control_role,
                source_file=source_filename,
                source_row=row_num,
                validation_status=val_status,
                validation_flags=row_warnings,
                is_excluded=False,
                is_demo=is_demo,
            )

            if val_status == ValidationStatus.VALID_ACCEPTED:
                accepted.append(obs)
            else:
                flagged.append(obs)

    report = ValidationReport(
        total_rows_inspected=len(df),
        accepted_count=len(accepted),
        flagged_count=len(flagged),
        rejected_count=len(rejected),
        issues=issues,
    )

    return IngestionResult(
        accepted_observations=accepted,
        flagged_observations=flagged,
        rejected_records=rejected,
        report=report,
    )
