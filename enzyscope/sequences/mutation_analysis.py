"""
Mutation analysis and variant coordinate mapping.
Distinguishes substitutions, insertions, and deletions.
Enforces 1-based biological coordinates vs 0-based software indexing.
Validates consistency between mutation labels and sequence data without silent repair.
"""

import re
from typing import List, Optional, Tuple
from Bio import Align
from pydantic import BaseModel, Field

from enzyscope.domain.exceptions import MutationAnnotationMismatchError


class MutationEvent(BaseModel):
    event_type: str  # "SUBSTITUTION", "INSERTION", "DELETION"
    position_1based: int
    index_0based: int
    ref_residue: str
    alt_residue: str
    label_hgvs: str
    is_annotated_match: Optional[bool] = None
    notes: Optional[str] = None


class MutationAnalysisResult(BaseModel):
    parent_id: str
    variant_id: str
    total_mutations: int
    substitutions: List[MutationEvent] = Field(default_factory=list)
    insertions: List[MutationEvent] = Field(default_factory=list)
    deletions: List[MutationEvent] = Field(default_factory=list)
    is_identical: bool = False
    inconsistencies: List[str] = Field(default_factory=list)


def parse_mutation_label(label: str) -> Optional[Tuple[str, int, str]]:
    """
    Parses standard single amino acid mutation string e.g. 'L124A' or 'p.Leu124Ala'.
    Returns (ref_aa, pos_1based, alt_aa).
    """
    clean = label.strip()
    match = re.match(r"^([A-Z])(\d+)([A-Z])$", clean, re.IGNORECASE)
    if match:
        return match.group(1).upper(), int(match.group(2)), match.group(3).upper()
    return None


def detect_mutations(
    ref_sequence: str,
    var_sequence: str,
    parent_id: str = "WT",
    variant_id: str = "VAR",
    declared_mutation_label: Optional[str] = None,
) -> MutationAnalysisResult:
    """
    Identifies all sequence variations between reference and variant.
    Maps coordinates in 1-based biological convention.
    Verifies declared mutation labels against actual sequence residues.
    """
    ref = "".join(ref_sequence.split()).upper()
    var = "".join(var_sequence.split()).upper()

    substitutions: List[MutationEvent] = []
    insertions: List[MutationEvent] = []
    deletions: List[MutationEvent] = []
    inconsistencies: List[str] = []

    if ref == var:
        return MutationAnalysisResult(
            parent_id=parent_id,
            variant_id=variant_id,
            total_mutations=0,
            is_identical=True,
        )

    # If sequences are same length, simple position-by-position comparison is exact and coordinate-stable
    if len(ref) == len(var):
        for idx, (r_aa, v_aa) in enumerate(zip(ref, var)):
            pos_1based = idx + 1
            if r_aa != v_aa:
                sub = MutationEvent(
                    event_type="SUBSTITUTION",
                    position_1based=pos_1based,
                    index_0based=idx,
                    ref_residue=r_aa,
                    alt_residue=v_aa,
                    label_hgvs=f"p.{r_aa}{pos_1based}{v_aa}",
                )
                substitutions.append(sub)
    else:
        # Align to determine indels
        aligner = Align.PairwiseAligner()
        aligner.mode = "global"
        aligner.open_gap_score = -10.0
        aligner.extend_gap_score = -0.5
        alns = aligner.align(ref, var)
        if alns:
            aln = alns[0]
            aln_ref, aln_var = aln[0], aln[1]
            ref_pos = 0
            for i, (cr, cv) in enumerate(zip(aln_ref, aln_var)):
                if cr != "-":
                    ref_pos += 1
                if cr == "-" and cv != "-":
                    insertions.append(
                        MutationEvent(
                            event_type="INSERTION",
                            position_1based=ref_pos,
                            index_0based=max(0, ref_pos - 1),
                            ref_residue="-",
                            alt_residue=cv,
                            label_hgvs=f"ins{ref_pos}_{cv}",
                        )
                    )
                elif cr != "-" and cv == "-":
                    deletions.append(
                        MutationEvent(
                            event_type="DELETION",
                            position_1based=ref_pos,
                            index_0based=ref_pos - 1,
                            ref_residue=cr,
                            alt_residue="-",
                            label_hgvs=f"del{cr}{ref_pos}",
                        )
                    )
                elif cr != cv:
                    substitutions.append(
                        MutationEvent(
                            event_type="SUBSTITUTION",
                            position_1based=ref_pos,
                            index_0based=ref_pos - 1,
                            ref_residue=cr,
                            alt_residue=cv,
                            label_hgvs=f"p.{cr}{ref_pos}{cv}",
                        )
                    )

    # Validate declared mutation label if provided
    if declared_mutation_label:
        parsed = parse_mutation_label(declared_mutation_label)
        if parsed:
            dec_ref, dec_pos, dec_alt = parsed
            # Check reference sequence residue at 1-based position
            if dec_pos < 1 or dec_pos > len(ref):
                inconsistencies.append(
                    f"Declared mutation '{declared_mutation_label}' specifies position {dec_pos}, "
                    f"which is outside reference sequence bounds (length {len(ref)})."
                )
            elif ref[dec_pos - 1] != dec_ref:
                inconsistencies.append(
                    f"Declared mutation '{declared_mutation_label}' expects reference residue '{dec_ref}' "
                    f"at position {dec_pos}, but reference sequence actually has '{ref[dec_pos - 1]}'."
                )
            elif dec_pos <= len(var) and var[dec_pos - 1] != dec_alt:
                inconsistencies.append(
                    f"Declared mutation '{declared_mutation_label}' expects variant residue '{dec_alt}' "
                    f"at position {dec_pos}, but variant sequence actually has '{var[dec_pos - 1]}'."
                )

    total = len(substitutions) + len(insertions) + len(deletions)

    return MutationAnalysisResult(
        parent_id=parent_id,
        variant_id=variant_id,
        total_mutations=total,
        substitutions=substitutions,
        insertions=insertions,
        deletions=deletions,
        is_identical=total == 0,
        inconsistencies=inconsistencies,
    )
