"""
Security control verification tests.
Tests file size thresholds, path traversal sanitization, CSV formula injection defense,
and safe sequence inputs.
"""

import pytest
from enzyscope.config import settings
from enzyscope.domain.exceptions import InvalidSequenceError, SecurityValidationError
from enzyscope.security.file_safety import (
    sanitize_cell_for_formula_injection,
    sanitize_filename,
    validate_file_size,
)
from enzyscope.sequences.validation import validate_protein_sequence


def test_oversized_file_rejected():
    large_payload = b"x" * 200
    with pytest.raises(SecurityValidationError) as exc:
        validate_file_size(large_payload, max_bytes=100)
    assert "exceeds maximum permitted threshold" in str(exc.value)


def test_path_traversal_sanitization():
    dangerous_inputs = [
        ("../../etc/shadow", "shadow"),
        ("..\\..\\windows\\system32\\cmd.exe", "cmd.exe"),
        ("normal.csv", "normal.csv"),
        ("file with spaces & symbols!#.csv", "file_with_spaces___symbols__.csv"),
    ]
    for raw, expected in dangerous_inputs:
        cleaned = sanitize_filename(raw)
        assert "/" not in cleaned
        assert "\\" not in cleaned
        assert cleaned == expected


def test_csv_formula_injection_defense():
    dangerous_cells = [
        ("=cmd|' /C calc'!A0", "'=cmd|' /C calc'!A0"),
        ("@SUM(1+1)*cmd|' /C calc'!A0", "'@SUM(1+1)*cmd|' /C calc'!A0"),
        ("+441234567890", "'+441234567890"),
        ("-5000", "'-5000"),
        ("\tDDE_LINK", "'\tDDE_LINK"),
        ("Normal Safe Text", "Normal Safe Text"),
    ]
    for cell_in, cell_out in dangerous_cells:
        assert sanitize_cell_for_formula_injection(cell_in) == cell_out


def test_injection_characters_in_protein_sequence_rejected():
    dangerous_sequences = [
        "MKTII'; DROP TABLE candidates; --",
        "<script>alert('xss')</script>",
        "MKALIV\x00NULLBYTE",
    ]
    for seq in dangerous_sequences:
        with pytest.raises(InvalidSequenceError):
            validate_protein_sequence(seq)
