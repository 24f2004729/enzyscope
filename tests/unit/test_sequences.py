"""
Unit tests for protein sequence parsing, validation, descriptors, alignment, and mutation mapping.
"""

import pytest
from enzyscope.domain.exceptions import InvalidSequenceError
from enzyscope.sequences.alignment import perform_pairwise_alignment
from enzyscope.sequences.descriptors import calculate_sequence_descriptors
from enzyscope.sequences.mutation_analysis import detect_mutations, parse_mutation_label
from enzyscope.sequences.parsing import parse_fasta_file
from enzyscope.sequences.validation import validate_protein_sequence


def test_sequence_validation_valid_and_invalid():
    # Valid standard sequence
    clean, checksum, warnings = validate_protein_sequence("  MKTIIALSYIFCLVFA  ")
    assert clean == "MKTIIALSYIFCLVFA"
    assert len(checksum) == 64
    assert len(warnings) == 0

    # Sequence with numbers or whitespace should be cleaned
    clean2, _, _ = validate_protein_sequence("10 MKT 20 IIA\n")
    assert clean2 == "MKTIIA"

    # Sequence with illegal characters should raise InvalidSequenceError
    with pytest.raises(InvalidSequenceError):
        validate_protein_sequence("MKTII123$%^")


def test_sequence_ambiguous_residues():
    clean, checksum, warnings = validate_protein_sequence("MKTXXZ", allow_ambiguous=True)
    assert clean == "MKTXXZ"
    assert len(warnings) > 0
    assert "ambiguous" in warnings[0].lower()


def test_fasta_parsing():
    fasta_text = """>sp|P00698|LYSC_CHICK Lysozyme C
KVFGRCELAAAMKRHGLDNYRGYSLGNWVCAAKFESNFNTQATNRNTDGSTDYGILQINSRWWCNDGRTP
GSRNLCNIPCSALLSSDITASVNCAKKIVSDGNGMNAWVAWRNRCKGTDVQAWIRGCRL
>synthetic|002 Test mutant
KVFGRCELAAAMKRHGLDNYR
"""
    records = parse_fasta_file(fasta_text.encode("utf-8"))
    assert len(records) == 2
    assert records[0].id == "sp|P00698|LYSC_CHICK"
    assert records[0].length == 129
    assert records[1].id == "synthetic|002"
    assert records[1].length == 21


def test_sequence_descriptors():
    # Ubiquitin-like short sequence: MQIFVKTLTG
    seq = "MQIFVKTLTG"
    desc = calculate_sequence_descriptors(seq)
    assert desc.length == 10
    assert desc.molecular_weight_da > 1000.0
    assert 3.0 <= desc.theoretical_pi <= 12.0
    assert desc.is_theoretical_estimate is True
    assert "M" in desc.residue_frequencies


def test_pairwise_alignment_denominators():
    ref = "MKALIV"
    query = "MKAL"
    aln = perform_pairwise_alignment(query, ref, mode="global")
    assert aln.matches == 4
    # Over alignment length (6): 4/6 = 66.67%
    assert aln.pct_identity_alignment_len == 66.67
    # Over shorter sequence (4): 4/4 = 100%
    assert aln.pct_identity_shorter_seq == 100.0
    # Over reference sequence (6): 4/6 = 66.67%
    assert aln.pct_identity_ref_seq == 66.67


def test_mutation_mapping_substitution():
    ref = "MKALIV"
    var = "MKGLIV"  # A3G
    res = detect_mutations(ref, var, declared_mutation_label="A3G")
    assert res.total_mutations == 1
    assert len(res.substitutions) == 1
    sub = res.substitutions[0]
    assert sub.position_1based == 3
    assert sub.index_0based == 2
    assert sub.ref_residue == "A"
    assert sub.alt_residue == "G"
    assert len(res.inconsistencies) == 0


def test_mutation_mapping_inconsistent_label():
    ref = "MKALIV"
    var = "MKGLIV"
    # Declaring L3G when position 3 is actually A
    res = detect_mutations(ref, var, declared_mutation_label="L3G")
    assert len(res.inconsistencies) > 0
    assert "expects reference residue 'L' at position 3, but reference sequence actually has 'A'" in res.inconsistencies[0]
