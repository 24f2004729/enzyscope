"""
Scientific validation tests with hand-checkable analytical benchmarks.
Verifies mathematical and biochemical invariants.
"""

import math
import numpy as np
import pytest

from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.assays.quality_control import validate_batch_controls
from enzyscope.assays.replicate_analysis import calculate_replicate_summary
from enzyscope.domain.entities import AssayDefinition, EnzymeCandidate, ExperimentalObservation
from enzyscope.domain.enums import (
    ControlRole,
    MeasurementType,
    OptimizationDirection,
    RecommendationCategory,
)
from enzyscope.domain.exceptions import IncomparableAssaysError, IncompatibleUnitsError
from enzyscope.prioritization.evidence import build_candidate_evidence_profiles
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)
from enzyscope.sequences.descriptors import calculate_sequence_descriptors
from enzyscope.sequences.mutation_analysis import detect_mutations
from enzyscope.sequences.validation import validate_protein_sequence
from enzyscope.statistics.comparisons import compare_candidates


def test_zero_variance_identical_replicates():
    """Identical replicates must have SD == 0, SEM == 0, and CI == mean."""
    obs = [
        ExperimentalObservation(
            id=f"O-{i}",
            sample_id="SAMPLE-IDENTICAL",
            assay_id="ASSAY-01",
            batch_id="B1",
            raw_measurement=25.0,
            original_units="U/mg",
        )
        for i in range(4)
    ]
    summary = calculate_replicate_summary(obs)
    assert summary is not None
    assert summary.mean == 25.0
    assert summary.median == 25.0
    assert summary.std_dev == 0.0
    assert summary.std_error == 0.0
    assert summary.ci_95_lower == 25.0
    assert summary.ci_95_upper == 25.0


def test_hand_calculated_variance_and_sem():
    """Benchmark on hand-verified numbers: [2, 4, 4, 4, 5, 5, 7, 9]."""
    # Sum = 40, n = 8, mean = 5.0
    # Deviations: -3, -1, -1, -1, 0, 0, +2, +4
    # Sum of squares = 9 + 1 + 1 + 1 + 0 + 0 + 4 + 16 = 32
    # Sample variance (ddof=1) = 32 / 7 = 4.571428...
    # Sample SD = sqrt(32/7) = 2.1380899...
    # SEM = SD / sqrt(8) = 0.7559289...
    data = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    obs = [
        ExperimentalObservation(
            id=f"O-{i}",
            sample_id="BENCHMARK",
            assay_id="ASSAY-01",
            batch_id="B1",
            raw_measurement=v,
            original_units="U/mg",
        )
        for i, v in enumerate(data)
    ]
    summary = calculate_replicate_summary(obs)
    assert summary is not None
    assert math.isclose(summary.mean, 5.0)
    assert math.isclose(summary.std_dev, math.sqrt(32.0 / 7.0), rel_tol=1e-5)
    assert math.isclose(summary.std_error, math.sqrt(32.0 / 7.0) / math.sqrt(8.0), rel_tol=1e-5)


def test_missing_evidence_is_never_assigned_zero():
    """Candidate with missing assay must receive INSUFFICIENT_EVIDENCE, not zero-imputed score."""
    c1 = EnzymeCandidate(id="CAN-A", name="Candidate A", sequence="MKALIV")
    c2 = EnzymeCandidate(id="CAN-B", name="Candidate B", sequence="MKGLIV")

    assay_act = AssayDefinition(id="ACT", name="Activity", measurement_type=MeasurementType.INITIAL_VELOCITY, measurement_units="U/mg")
    assay_tm = AssayDefinition(id="TM", name="Thermostability", measurement_type=MeasurementType.THERMOSTABILITY_TM, measurement_units="°C")

    # CAN-A has both, CAN-B missing TM
    obs = [
        ExperimentalObservation(id="O1", sample_id="S1", candidate_id="CAN-A", assay_id="ACT", batch_id="B1", raw_measurement=50.0, original_units="U/mg"),
        ExperimentalObservation(id="O2", sample_id="S1", candidate_id="CAN-A", assay_id="TM", batch_id="B1", raw_measurement=60.0, original_units="°C"),
        ExperimentalObservation(id="O3", sample_id="S2", candidate_id="CAN-B", assay_id="ACT", batch_id="B1", raw_measurement=95.0, original_units="U/mg"),
    ]

    profiles = build_candidate_evidence_profiles([c1, c2], obs, [assay_act, assay_tm], required_assay_ids=["ACT", "TM"])
    config = PrioritizationConfig(
        criteria=[
            ScoringCriterion(feature_name="assay_ACT", weight=0.5),
            ScoringCriterion(feature_name="assay_TM", weight=0.5),
        ],
        require_all_features=True,
    )

    ranked = rank_candidates(profiles, config)
    score_b = next(s for s in ranked if s.candidate_id == "CAN-B")
    assert score_b.composite_score is None
    assert score_b.recommendation == RecommendationCategory.INSUFFICIENT_EVIDENCE
    assert "assay_TM" in score_b.missing_features


def test_failed_controls_detection():
    """Batch with elevated blank signal must fail validation."""
    assay = AssayDefinition(
        id="ASSAY-QC",
        name="QC Assay",
        measurement_type=MeasurementType.INITIAL_VELOCITY,
        measurement_units="OD",
        validity_criteria={"max_blank_signal": 0.05, "min_signal_to_noise": 3.0},
    )

    # Blank signal = 0.20 (> 0.05 threshold)
    obs = [
        ExperimentalObservation(
            id="B-1", sample_id="BLANK", assay_id="ASSAY-QC", batch_id="B1",
            raw_measurement=0.20, original_units="OD", control_role=ControlRole.BLANK
        ),
        ExperimentalObservation(
            id="P-1", sample_id="POS", assay_id="ASSAY-QC", batch_id="B1",
            raw_measurement=0.40, original_units="OD", control_role=ControlRole.POSITIVE_CONTROL
        ),
    ]

    report = validate_batch_controls(obs, assay)
    assert "B1" in report
    assert report["B1"].is_valid is False
    assert any("exceeds threshold" in iss for iss in report["B1"].issues)


def test_incompatible_assays_blocks_comparison():
    """Attempting to compare measurements from two distinct assays must raise IncomparableAssaysError."""
    obs_a = [ExperimentalObservation(id="O1", sample_id="S1", assay_id="ASSAY-1", batch_id="B1", raw_measurement=10.0, original_units="U/mg")]
    obs_b = [ExperimentalObservation(id="O2", sample_id="S2", assay_id="ASSAY-2", batch_id="B1", raw_measurement=10.0, original_units="U/mg")]

    with pytest.raises(IncomparableAssaysError):
        compare_candidates(obs_a, obs_b)
