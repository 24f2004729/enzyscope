"""
Unit tests for data ingestion, column mapping, security, and multi-tier validation.
"""

import io
import pandas as pd
import pytest

from enzyscope.domain.enums import ValidationStatus, ControlRole
from enzyscope.domain.exceptions import SecurityValidationError
from enzyscope.ingestion.column_mapping import ColumnMapping, infer_column_mapping
from enzyscope.ingestion.readers import read_tabular_preview, parse_full_table
from enzyscope.ingestion.validation import validate_and_transform_table
from enzyscope.security.file_safety import (
    sanitize_cell_for_formula_injection,
    sanitize_filename,
    validate_file_size,
)


def test_sanitize_filename():
    assert sanitize_filename("../../../etc/passwd") == "passwd"
    assert sanitize_filename("..\\..\\secret.csv") == "secret.csv"
    assert sanitize_filename("normal_file.csv") == "normal_file.csv"
    assert sanitize_filename(".hidden") == "upload_.hidden"


def test_formula_injection_sanitization():
    assert sanitize_cell_for_formula_injection("=cmd|' /C calc'!A0") == "'=cmd|' /C calc'!A0"
    assert sanitize_cell_for_formula_injection("+12345") == "'+12345"
    assert sanitize_cell_for_formula_injection("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert sanitize_cell_for_formula_injection("normal_text") == "normal_text"


def test_file_size_validation():
    small_data = b"hello,world\n1,2"
    assert validate_file_size(small_data, max_bytes=100) == len(small_data)
    with pytest.raises(SecurityValidationError):
        validate_file_size(small_data, max_bytes=5)


def test_infer_column_mapping():
    cols = ["Sample_ID", "Candidate_Enzyme", "Hydrolysis_Rate", "Unit", "Batch_Num", "Rep_Index", "Control_Type"]
    mapping = infer_column_mapping(cols)
    assert mapping["sample_id"] == "Sample_ID"
    assert mapping["candidate_id"] == "Candidate_Enzyme"
    assert mapping["raw_measurement"] == "Hydrolysis_Rate"
    assert mapping["units"] == "Unit"
    assert mapping["batch_id"] == "Batch_Num"
    assert mapping["replicate_id"] == "Rep_Index"
    assert mapping["control_role"] == "Control_Type"


def test_multi_tier_validation():
    csv_data = """sample,enzyme,value,units,batch,replicate,role
S1,CAN-01,10.5,U/mg,B1,rep1,sample
S1,CAN-01,11.2,U/mg,B1,rep2,sample
S1,CAN-01,10.8,U/mg,B1,rep1,sample
S2,CAN-01,INVALID,U/mg,B1,rep1,sample
S3,CAN-99,14.0,U/mg,B1,rep1,sample
S4,CAN-01,NaN,U/mg,B1,rep1,sample
"""
    df = pd.read_csv(io.StringIO(csv_data))
    mapping = ColumnMapping(
        sample_id="sample",
        candidate_id="enzyme",
        raw_measurement="value",
        units="units",
        batch_id="batch",
        replicate_id="replicate",
        control_role="role",
        default_assay_id="ASSAY-01",
    )

    known_cands = {"CAN-01"}
    result = validate_and_transform_table(
        df,
        mapping,
        source_filename="test.csv",
        known_candidate_ids=known_cands,
    )

    # S1 rep1 (first) and S1 rep2 should be accepted
    # S1 rep1 (second) is duplicate replicate -> rejected
    # S2 INVALID numeric -> rejected
    # S4 NaN -> rejected
    # S3 CAN-99 is unknown candidate -> flagged for review
    assert result.report.total_rows_inspected == 6
    assert result.report.accepted_count == 2
    assert result.report.flagged_count == 1
    assert result.report.rejected_count == 3

    assert len(result.accepted_observations) == 2
    assert len(result.flagged_observations) == 1
    assert result.flagged_observations[0].validation_status == ValidationStatus.VALID_FLAGGED
    assert len(result.rejected_records) == 3
