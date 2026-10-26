"""
Safe CSV and tabular data reader for EnzyScope.
Supports auto-detection of delimiters, safe encodings, and row limits.
"""

import csv
import io
from pathlib import Path
from typing import BinaryIO, List, Optional, Tuple, Union
import pandas as pd

from enzyscope.domain.exceptions import SecurityValidationError
from enzyscope.security.file_safety import sanitize_filename, validate_file_size


def read_tabular_preview(
    source: Union[bytes, BinaryIO, Path, str],
    max_preview_rows: int = 20,
) -> Tuple[pd.DataFrame, int, List[str]]:
    """
    Safely reads first few rows for user inspection and column mapping.
    Returns (preview_df, total_rows_count, column_names).
    """
    raw_bytes: bytes
    if isinstance(source, bytes):
        raw_bytes = source
    elif isinstance(source, (Path, str)):
        path = Path(source)
        validate_file_size(path)
        with open(path, "rb") as f:
            raw_bytes = f.read()
    else:
        validate_file_size(source)
        raw_bytes = source.read()

    # Try common safe encodings
    text = ""
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue

    if not text:
        raise SecurityValidationError("Unable to decode uploaded file as valid text (UTF-8 or Latin-1 required).")

    # Detect delimiter safely
    sample = text[:4096]
    delimiter = ","
    try:
        sniffer = csv.Sniffer()
        dialect = sniffer.sniff(sample, delimiters=[",", "\t", ";"])
        delimiter = dialect.delimiter
    except Exception:
        if "\t" in sample and "," not in sample:
            delimiter = "\t"
        elif ";" in sample and "," not in sample:
            delimiter = ";"

    df_full = pd.read_csv(io.StringIO(text), sep=delimiter, dtype=str)
    preview_df = df_full.head(max_preview_rows).copy()
    columns = list(df_full.columns)
    total_rows = len(df_full)

    return preview_df, total_rows, columns


def parse_full_table(
    source: Union[bytes, BinaryIO, Path, str],
    delimiter: Optional[str] = None,
) -> pd.DataFrame:
    """Parses the entire tabular file into a pandas DataFrame."""
    raw_bytes: bytes
    if isinstance(source, bytes):
        raw_bytes = source
    elif isinstance(source, (Path, str)):
        path = Path(source)
        validate_file_size(path)
        with open(path, "rb") as f:
            raw_bytes = f.read()
    else:
        validate_file_size(source)
        raw_bytes = source.read()

    text = ""
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue

    if not text:
        raise SecurityValidationError("Invalid file encoding.")

    if delimiter is None:
        sample = text[:4096]
        try:
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(sample, delimiters=[",", "\t", ";"])
            delimiter = dialect.delimiter
        except Exception:
            delimiter = "\t" if "\t" in sample and "," not in sample else ","

    return pd.read_csv(io.StringIO(text), sep=delimiter)
