"""
Sequence analysis module for FASTA ingestion, validation, descriptors,
pairwise alignment, and mutation coordinate mapping.
"""

from enzyscope.sequences.alignment import (
    AlignmentResult,
    check_external_alignment_tools,
    perform_pairwise_alignment,
)
from enzyscope.sequences.descriptors import (
    SequenceDescriptors,
    calculate_sequence_descriptors,
)
from enzyscope.sequences.mutation_analysis import (
    MutationAnalysisResult,
    MutationEvent,
    detect_mutations,
    parse_mutation_label,
)
from enzyscope.sequences.parsing import (
    ParsedSequenceRecord,
    parse_fasta_file,
)
from enzyscope.sequences.validation import (
    validate_protein_sequence,
)

__all__ = [
    "AlignmentResult",
    "check_external_alignment_tools",
    "perform_pairwise_alignment",
    "SequenceDescriptors",
    "calculate_sequence_descriptors",
    "MutationAnalysisResult",
    "MutationEvent",
    "detect_mutations",
    "parse_mutation_label",
    "ParsedSequenceRecord",
    "parse_fasta_file",
    "validate_protein_sequence",
]
