"""
Provenance recording for uploaded experimental datasets.
"""

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class IngestionProvenance(BaseModel):
    filename: str
    file_checksum_sha256: str
    imported_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_rows: int
    accepted_rows: int
    flagged_rows: int
    rejected_rows: int
    mapping_used: Dict[str, Any]
    metadata: Dict[str, Any] = Field(default_factory=dict)


def compute_file_sha256(content: bytes) -> str:
    """Calculates SHA-256 hash of raw file content."""
    return hashlib.sha256(content).hexdigest()
