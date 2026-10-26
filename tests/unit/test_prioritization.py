"""
Unit tests for candidate prioritization, evidence profiling, missing-data integrity, and sensitivity analysis.
"""

import pytest
from enzyscope.domain.entities import AssayDefinition, EnzymeCandidate, ExperimentalObservation
from enzyscope.domain.enums import (
    MeasurementType,
    OptimizationDirection,
    RecommendationCategory,
)
from enzyscope.prioritization.evidence import build_candidate_evidence_profiles
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)
from enzyscope.prioritization.uncertainty import run_weight_sensitivity_analysis


def test_prioritization_missing_data_never_defaults_to_zero():
    # 2 candidates: C1 has both assays, C2 is missing thermal assay
    c1 = EnzymeCandidate(id="CAN-1", name="Candidate 1", sequence="MKALIV")
    c2 = EnzymeCandidate(id="CAN-2", name="Candidate 2", sequence="MKGLIV")

    assay_act = AssayDefinition(
        id="ASSAY-ACT",
        name="Activity",
        measurement_type=MeasurementType.INITIAL_VELOCITY,
        measurement_units="U/mg",
    )
    assay_tm = AssayDefinition(
        id="ASSAY-TM",
        name="Thermostability",
        measurement_type=MeasurementType.THERMOSTABILITY_TM,
        measurement_units="°C",
    )

    obs = [
        # C1 has activity and Tm
        ExperimentalObservation(id="O1", sample_id="S1", candidate_id="CAN-1", assay_id="ASSAY-ACT", batch_id="B1", raw_measurement=50.0, original_units="U/mg"),
        ExperimentalObservation(id="O2", sample_id="S1", candidate_id="CAN-1", assay_id="ASSAY-TM", batch_id="B1", raw_measurement=65.0, original_units="°C"),
        # C2 only has activity, NO TM!
        ExperimentalObservation(id="O3", sample_id="S2", candidate_id="CAN-2", assay_id="ASSAY-ACT", batch_id="B1", raw_measurement=80.0, original_units="U/mg"),
    ]

    profiles = build_candidate_evidence_profiles([c1, c2], obs, [assay_act, assay_tm], required_assay_ids=["ASSAY-ACT", "ASSAY-TM"])
    assert "ASSAY-TM" in profiles["CAN-2"].missing_features

    config = PrioritizationConfig(
        criteria=[
            ScoringCriterion(feature_name="assay_ASSAY-ACT", weight=0.6, direction=OptimizationDirection.HIGHER_IS_BETTER),
            ScoringCriterion(feature_name="assay_ASSAY-TM", weight=0.4, direction=OptimizationDirection.HIGHER_IS_BETTER),
        ],
        require_all_features=True,
    )

    ranked = rank_candidates(profiles, config)
    assert len(ranked) == 2

    c1_score = next(r for r in ranked if r.candidate_id == "CAN-1")
    c2_score = next(r for r in ranked if r.candidate_id == "CAN-2")

    assert c1_score.rank == 1
    assert c1_score.composite_score is not None
    assert c2_score.rank is None
    assert c2_score.composite_score is None
    assert c2_score.recommendation == RecommendationCategory.INSUFFICIENT_EVIDENCE
    assert "assay_ASSAY-TM" in c2_score.missing_features


def test_ranking_direction_and_weights():
    # 2 candidates with all features
    c1 = EnzymeCandidate(id="CAN-1", name="Candidate 1", sequence="MKALIV")
    c2 = EnzymeCandidate(id="CAN-2", name="Candidate 2", sequence="MKGLIV")

    assay_act = AssayDefinition(id="ACT", name="Activity", measurement_type=MeasurementType.INITIAL_VELOCITY, measurement_units="U/mg")
    obs = [
        ExperimentalObservation(id="O1", sample_id="S1", candidate_id="CAN-1", assay_id="ACT", batch_id="B1", raw_measurement=100.0, original_units="U/mg"),
        ExperimentalObservation(id="O2", sample_id="S2", candidate_id="CAN-2", assay_id="ACT", batch_id="B1", raw_measurement=50.0, original_units="U/mg"),
    ]

    profiles = build_candidate_evidence_profiles([c1, c2], obs, [assay_act])
    config = PrioritizationConfig(
        criteria=[
            ScoringCriterion(feature_name="assay_ACT", weight=1.0, direction=OptimizationDirection.HIGHER_IS_BETTER)
        ]
    )

    ranked = rank_candidates(profiles, config)
    assert ranked[0].candidate_id == "CAN-1"
    assert ranked[0].composite_score == 100.0
    assert ranked[1].candidate_id == "CAN-2"
    assert ranked[1].composite_score == 0.0


def test_sensitivity_analysis():
    c1 = EnzymeCandidate(id="CAN-1", name="C1", sequence="MKALIV")
    c2 = EnzymeCandidate(id="CAN-2", name="C2", sequence="MKGLIV")

    assay_a = AssayDefinition(id="A", name="A", measurement_type=MeasurementType.INITIAL_VELOCITY, measurement_units="U/mg")
    assay_b = AssayDefinition(id="B", name="B", measurement_type=MeasurementType.THERMOSTABILITY_TM, measurement_units="°C")

    # Trade-off: C1 high in A, low in B; C2 high in B, low in A
    obs = [
        ExperimentalObservation(id="O1", sample_id="S1", candidate_id="CAN-1", assay_id="A", batch_id="B1", raw_measurement=100.0, original_units="U/mg"),
        ExperimentalObservation(id="O2", sample_id="S1", candidate_id="CAN-1", assay_id="B", batch_id="B1", raw_measurement=40.0, original_units="°C"),
        ExperimentalObservation(id="O3", sample_id="S2", candidate_id="CAN-2", assay_id="A", batch_id="B1", raw_measurement=40.0, original_units="U/mg"),
        ExperimentalObservation(id="O4", sample_id="S2", candidate_id="CAN-2", assay_id="B", batch_id="B1", raw_measurement=100.0, original_units="°C"),
    ]

    profiles = build_candidate_evidence_profiles([c1, c2], obs, [assay_a, assay_b])
    # Equal weights 0.5, 0.5
    config = PrioritizationConfig(
        criteria=[
            ScoringCriterion(feature_name="assay_A", weight=0.5),
            ScoringCriterion(feature_name="assay_B", weight=0.5),
        ]
    )

    report = run_weight_sensitivity_analysis(profiles, config, perturbation_pct=0.20)
    assert report.perturbations_tested > 0
