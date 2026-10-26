"""
FASTA sequence ingestion and record extraction using Biopython.
"""

import io
from pathlib import Path
from typing import BinaryIO, List, Tuple, Union
from Bio import SeqIO
from pydantic import BaseModel, Field

from enzyscope.domain.entities import EnzymeCandidate
from enzyscope.domain.exceptions import InvalidSequenceError, SecurityValidationError
from enzyscope.security.file_safety import validate_file_size
from enzyscope.sequences.validation import validate_protein_sequence


class ParsedSequenceRecord(BaseModel):
    id: str
    description: str
    sequence: str
    length: int
    checksum: str
    warnings: List[str] = Field(default_factory=list)


def parse_fasta_file(
    source: Union[bytes, BinaryIO, Path, str],
    allow_ambiguous: bool = True,
) -> List[ParsedSequenceRecord]:
    """
    Parses a FASTA file or byte stream into validated protein sequence records.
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

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = raw_bytes.decode("latin-1")
        except Exception:
            raise SecurityValidationError("Invalid text encoding in FASTA file.")

    if not text.strip().startswith(">"):
        raise InvalidSequenceError("FASTA file must begin with a '>' header record.")

    stream = io.StringIO(text)
    records: List[ParsedSequenceRecord] = []

    for bio_rec in SeqIO.parse(stream, "fasta"):
        raw_seq = str(bio_rec.seq)
        clean_seq, checksum, warnings = validate_protein_sequence(raw_seq, allow_ambiguous=allow_ambiguous)

        rec_id = bio_rec.id.strip() if bio_rec.id else f"SEQ-{len(records) + 1:03d}"
        desc = bio_rec.description.strip() if bio_rec.description else rec_id

        records.append(
            ParsedSequenceRecord(
                id=rec_id,
                description=desc,
                sequence=clean_seq,
                length=len(clean_seq),
                checksum=checksum,
                warnings=warnings,
            )
        )

    if not records:
        raise InvalidSequenceError("No valid FASTA records found in input.")

    return records
