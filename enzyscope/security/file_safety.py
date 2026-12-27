"""
Security checks for file handling, upload size limits, path sanitization,
and CSV formula injection protection.
"""

import os
import re
from pathlib import Path
from typing import BinaryIO, Union
from enzyscope.config import settings
from enzyscope.domain.exceptions import SecurityValidationError


def sanitize_filename(filename: str) -> str:
    """
    Strips directory traversals and dangerous characters from uploaded filenames.
    Returns a safe alphanumeric filename with simple extension.
    """
    clean_name = os.path.basename(filename.replace("\\", "/"))
    clean_name = re.sub(r"[^\w\.\-]", "_", clean_name)
    if clean_name.startswith("."):
        clean_name = f"upload_{clean_name}"
    return clean_name or "uploaded_file.csv"


def validate_file_size(file_obj: Union[BinaryIO, bytes, Path], max_bytes: int = settings.MAX_UPLOAD_SIZE_BYTES) -> int:
    """
    Validates that file content does not exceed allowed byte threshold.
    Returns total byte size.
    """
    if isinstance(file_obj, bytes):
        size = len(file_obj)
    elif isinstance(file_obj, Path):
        size = file_obj.stat().st_size
    else:
        file_obj.seek(0, os.SEEK_END)
        size = file_obj.tell()
        file_obj.seek(0)

    if size > max_bytes:
        raise SecurityValidationError(
            f"File size ({size:,} bytes) exceeds maximum permitted threshold ({max_bytes:,} bytes)."
        )
    return size


def sanitize_cell_for_formula_injection(value: str) -> str:
    """
    Protects against CSV Formula Injection (DDE injection).
    Prepends a single quote if string begins with =, +, -, @, tab, or carriage return.
    """
    if not isinstance(value, str) or not value:
        return value
    raw_first = value[0]
    stripped_spaces = value.lstrip(" ")
    first_char = stripped_spaces[0] if stripped_spaces else ""
    if raw_first in ("=", "+", "-", "@", "\t", "\r") or first_char in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value
