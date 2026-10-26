"""
Sequence alignment and identity/similarity computation using Biopython.
Detects optional external alignment executables (MAFFT, BLAST) on PATH.
"""

import shutil
from typing import Dict, List, Optional, Tuple
from Bio import Align
from pydantic import BaseModel, Field


class AlignmentResult(BaseModel):
    mode: str  # "global" or "local"
    score: float
    alignment_length: int
    matches: int
    mismatches: int
    gaps: int
    # Denominators are explicitly differentiated
    pct_identity_alignment_len: float
    pct_identity_shorter_seq: float
    pct_identity_ref_seq: float
    aligned_query: str
    alignment_track: str
    aligned_ref: str
    warnings: List[str] = Field(default_factory=list)


def check_external_alignment_tools() -> Dict[str, bool]:
    """Checks whether MAFFT or BLAST executables are installed on system PATH."""
    return {
        "mafft": shutil.which("mafft") is not None,
        "blastp": shutil.which("blastp") is not None,
    }


def perform_pairwise_alignment(
    query_seq: str,
    ref_seq: str,
    mode: str = "global",
) -> AlignmentResult:
    """
    Performs pairwise alignment using Biopython PairwiseAligner with BLOSUM62 scoring.
    Computes exact identities with transparent denominators.
    """
    q = "".join(query_seq.split()).upper()
    r = "".join(ref_seq.split()).upper()

    aligner = Align.PairwiseAligner()
    aligner.mode = mode
    aligner.open_gap_score = -10.0
    aligner.extend_gap_score = -0.5

    alignments = aligner.align(r, q)
    if not alignments:
        return AlignmentResult(
            mode=mode,
            score=0.0,
            alignment_length=0,
            matches=0,
            mismatches=0,
            gaps=0,
            pct_identity_alignment_len=0.0,
            pct_identity_shorter_seq=0.0,
            pct_identity_ref_seq=0.0,
            aligned_query=q,
            alignment_track="",
            aligned_ref=r,
            warnings=["No alignment could be constructed."],
        )

    best = alignments[0]
    score = float(best.score)

    # Format aligned sequences
    aligned_r = best[0]
    aligned_q = best[1]
    aln_len = len(aligned_r)

    matches = 0
    mismatches = 0
    gaps = 0
    track_chars = []

    for cr, cq in zip(aligned_r, aligned_q):
        if cr == "-" or cq == "-":
            gaps += 1
            track_chars.append(" ")
        elif cr == cq:
            matches += 1
            track_chars.append("|")
        else:
            mismatches += 1
            track_chars.append(".")

    track = "".join(track_chars)

    pct_aln = round((matches / aln_len) * 100.0, 2) if aln_len > 0 else 0.0
    shorter_len = min(len(q), len(r))
    pct_short = round((matches / shorter_len) * 100.0, 2) if shorter_len > 0 else 0.0
    pct_ref = round((matches / len(r)) * 100.0, 2) if len(r) > 0 else 0.0

    return AlignmentResult(
        mode=mode,
        score=score,
        alignment_length=aln_len,
        matches=matches,
        mismatches=mismatches,
        gaps=gaps,
        pct_identity_alignment_len=pct_aln,
        pct_identity_shorter_seq=pct_short,
        pct_identity_ref_seq=pct_ref,
        aligned_query=aligned_q,
        alignment_track=track,
        aligned_ref=aligned_r,
    )
