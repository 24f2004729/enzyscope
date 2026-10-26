"""
Protein sequence validation and IUPAC amino-acid symbol verification.
"""

import re
from typing import List, Set, Tuple
from enzyscope.domain.entities import compute_sha256
from enzyscope.domain.exceptions import InvalidSequenceError

STANDARD_AMINO_ACIDS: Set[str] = {
    "A", "C", "D", "E", "F", "G", "H", "I", "K", "L",
    "M", "N", "P", "Q", "R", "S", "T", "V", "W", "Y"
}

# Ambiguous and non-standard IUPAC amino acid symbols
# B (Asx: Asp/Asn), Z (Glx: Glu/Gln), J (Xle: Leu/Ile), X (unknown), U (Sec: selenocysteine), O (Pyl: pyrrolysine)
AMBIGUOUS_AMINO_ACIDS: Set[str] = {"B", "Z", "J", "X", "U", "O"}


def validate_protein_sequence(
    sequence: str,
    allow_ambiguous: bool = True,
) -> Tuple[str, str, List[str]]:
    """
    Validates, normalizes, and computes checksum for an amino-acid sequence.
    Returns (cleaned_sequence, sha256_checksum, warnings).
    Raises InvalidSequenceError on illegal non-amino acid characters.
    """
    if not sequence or not sequence.strip():
        raise InvalidSequenceError("Sequence cannot be empty or whitespace.")

    # Remove all whitespace, newlines, and numbers (e.g. from pasted GenBank files)
    cleaned = re.sub(r"[\s\d]", "", sequence).upper()

    if not cleaned:
        raise InvalidSequenceError("Sequence contains no valid residue characters.")

    warnings: List[str] = []
    illegal_chars = set()
    ambiguous_found = set()

    for pos, char in enumerate(cleaned):
        if char in STANDARD_AMINO_ACIDS:
            continue
        elif char in AMBIGUOUS_AMINO_ACIDS:
            ambiguous_found.add(char)
            if not allow_ambiguous:
                illegal_chars.add(char)
        else:
            illegal_chars.add(char)

    if illegal_chars:
        raise InvalidSequenceError(
            f"Sequence contains illegal characters: {sorted(list(illegal_chars))}. "
            f"Only valid IUPAC amino-acid symbols are permitted."
        )

    if ambiguous_found:
        warnings.append(
            f"Sequence contains ambiguous/uncommon IUPAC residues: {sorted(list(ambiguous_found))}. "
            f"Theoretical descriptors and alignments may require approximation."
        )

    checksum = compute_sha256(cleaned)
    return cleaned, checksum, warnings
