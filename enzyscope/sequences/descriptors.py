"""
Physicochemical descriptors and theoretical sequence-derived properties.
Calculates molecular weight, theoretical isoelectric point, hydropathy (GRAVY),
charge, and amino acid composition.
Clearly labeled as theoretical estimates, never experimental measurements.
"""

from typing import Dict, List, Optional
from Bio.SeqUtils.ProtParam import ProteinAnalysis
from pydantic import BaseModel, Field

# Kyte-Doolittle hydropathy scale
KYTE_DOOLITTLE = {
    "A": 1.8, "C": 2.5, "D": -3.5, "E": -3.5, "F": 2.8,
    "G": -0.4, "H": -3.2, "I": 4.5, "K": -3.9, "L": 3.8,
    "M": 1.9, "N": -3.5, "P": -1.6, "Q": -3.5, "R": -4.5,
    "S": -0.8, "T": -0.7, "V": 4.2, "W": -0.9, "Y": -1.3,
}


class SequenceDescriptors(BaseModel):
    length: int
    molecular_weight_da: float = Field(..., description="Calculated theoretical molecular weight in Daltons")
    theoretical_pi: float = Field(..., description="Theoretical isoelectric point")
    charge_at_ph74: float = Field(..., description="Estimated net charge at pH 7.4")
    gravy_hydropathy: float = Field(..., description="Grand Average of Hydropathy (Kyte-Doolittle)")
    aromaticity: float = Field(..., description="Relative frequency of Phe+Trp+Tyr")
    instability_index: Optional[float] = Field(None, description="Guruprasad instability index estimate")
    residue_frequencies: Dict[str, float] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    is_theoretical_estimate: bool = True


def calculate_sequence_descriptors(sequence: str) -> SequenceDescriptors:
    """
    Computes theoretical sequence descriptors using Biopython ProtParam.
    Handles ambiguous residues safely.
    """
    clean_seq = "".join(sequence.split()).upper()
    warnings: List[str] = []

    # If sequence contains non-standard amino acids (B, Z, J, X, U, O), ProtParam may raise error.
    # We replace them with 'A' solely for an approximate MW calculation if present, and warn.
    standard_seq = ""
    has_ambiguous = False
    for char in clean_seq:
        if char in "ACDEFGHIKLMNPQRSTVWY":
            standard_seq += char
        else:
            standard_seq += "A"
            has_ambiguous = True

    if has_ambiguous:
        warnings.append(
            "Sequence contains ambiguous/uncommon residues. Theoretical descriptors are approximated."
        )

    analysis = ProteinAnalysis(standard_seq)
    mw = float(analysis.molecular_weight())
    pi = float(analysis.isoelectric_point())
    charge = float(analysis.charge_at_pH(7.4))
    gravy = float(analysis.gravy())
    aromaticity = float(analysis.aromaticity())
    try:
        instability = float(analysis.instability_index())
    except Exception:
        instability = None

    # Exact residue count & frequencies on clean_seq
    length = len(clean_seq)
    counts: Dict[str, int] = {}
    for char in clean_seq:
        counts[char] = counts.get(char, 0) + 1

    frequencies = {aa: round(counts[aa] / length, 4) for aa in sorted(counts.keys())}

    return SequenceDescriptors(
        length=length,
        molecular_weight_da=round(mw, 2),
        theoretical_pi=round(pi, 2),
        charge_at_ph74=round(charge, 2),
        gravy_hydropathy=round(gravy, 3),
        aromaticity=round(aromaticity, 4),
        instability_index=round(instability, 2) if instability is not None else None,
        residue_frequencies=frequencies,
        warnings=warnings,
        is_theoretical_estimate=True,
    )
