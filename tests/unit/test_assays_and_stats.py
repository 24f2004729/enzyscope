"""
Unit tests for replicate analysis, normalization, quality control, and statistical comparisons.
"""

import math
import numpy as np
import pytest

from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.assays.normalization import normalize_observations
from enzyscope.assays.quality_control import (
    detect_outliers_iqr,
    detect_outliers_modified_zscore,
    validate_batch_controls,
)
from enzyscope.assays.replicate_analysis import calculate_replicate_summary
from enzyscope.domain.entities import AssayDefinition, ExperimentalObservation
from enzyscope.domain.enums import (
    ControlRole,
    MeasurementType,
    NormalizationMethod,
    OptimizationDirection,
    ReplicateType,
)
from enzyscope.domain.exceptions import IncomparableAssaysError, IncompatibleUnitsError
from enzyscope.statistics.comparisons import (
    check_comparability,
    compare_candidates,
    compute_cliffs_delta,
    compute_cohens_d,
)
from enzyscope.statistics.multiple_testing import adjust_pvalues_bh, adjust_pvalues_bonferroni
from enzyscope.statistics.uncertainty import bootstrap_mean_ci


def test_replicate_summary_known_values():
    # Observations: [10.0, 12.0, 14.0] -> mean=12.0, sample variance = ((4 + 0 + 4)/2) = 4, std=2.0
    obs = [
        ExperimentalObservation(
            id=f"OBS-{i}",
            sample_id="SAMPLE-1",
            assay_id="ASSAY-01",
            batch_id="B1",
            raw_measurement=val,
            original_units="U/mg",
        )
        for i, val in enumerate([10.0, 12.0, 14.0])
    ]
    summary = calculate_replicate_summary(obs)
    assert summary is not None
    assert summary.n_observations == 3
    assert math.isclose(summary.mean, 12.0)
    assert math.isclose(summary.median, 12.0)
    assert math.isclose(summary.std_dev, 2.0)
    assert math.isclose(summary.std_error, 2.0 / math.sqrt(3))
    assert math.isclose(summary.cv, 2.0 / 12.0)
    assert summary.cv_is_reliable is True


def test_replicate_summary_near_zero_mean():
    # Near zero mean should flag cv_is_reliable as False
    obs = [
        ExperimentalObservation(
            id=f"OBS-{i}",
            sample_id="SAMPLE-ZERO",
            assay_id="ASSAY-01",
            batch_id="B1",
            raw_measurement=val,
            original_units="mOD",
        )
        for i, val in enumerate([0.00001, -0.00001])
    ]
    summary = calculate_replicate_summary(obs)
    assert summary is not None
    assert summary.cv_is_reliable is False


def test_normalization_methods():
    obs = [
        ExperimentalObservation(
            id="B-1", sample_id="BLANK", assay_id="A1", batch_id="B1",
            raw_measurement=0.1, original_units="OD", control_role=ControlRole.BLANK
        ),
        ExperimentalObservation(
            id="R-1", sample_id="REF", assay_id="A1", batch_id="B1",
            raw_measurement=1.1, original_units="OD", control_role=ControlRole.REFERENCE_CANDIDATE
        ),
        ExperimentalObservation(
            id="S-1", sample_id="SAMP", assay_id="A1", batch_id="B1",
            raw_measurement=2.1, original_units="OD", control_role=ControlRole.SAMPLE
        ),
    ]

    # Fold change: (2.1 - 0.1) / (1.1 - 0.1) = 2.0 / 1.0 = 2.0
    updated, records = normalize_observations(obs, NormalizationMethod.FOLD_CHANGE_CONTROL)
    samp_norm = next(o for o in updated if o.id == "S-1")
    assert samp_norm.normalized_measurement is not None
    assert math.isclose(samp_norm.normalized_measurement, 2.0)


def test_outlier_detection_iqr_and_modified_zscore():
    # Normal cluster around 10, one extreme outlier at 100
    vals = [10.0, 10.2, 9.8, 10.1, 10.3, 100.0]
    obs = [
        ExperimentalObservation(
            id=f"O-{i}", sample_id="S1", assay_id="A1", batch_id="B1",
            raw_measurement=v, original_units="U/mg"
        )
        for i, v in enumerate(vals)
    ]

    outliers_iqr = detect_outliers_iqr(obs)
    assert len(outliers_iqr) == 1
    assert outliers_iqr[0].observation_id == "O-5"
    assert outliers_iqr[0].raw_measurement == 100.0
    assert outliers_iqr[0].percent_shift_if_excluded > 50.0

    outliers_z = detect_outliers_modified_zscore(obs)
    assert len(outliers_z) == 1
    assert outliers_z[0].observation_id == "O-5"


def test_comparability_enforcement():
    obs_a = [
        ExperimentalObservation(
            id="A-1", sample_id="CAN-A", assay_id="ASSAY-01", batch_id="B1",
            raw_measurement=10.0, original_units="U/mg"
        )
    ]
    obs_b_diff_assay = [
        ExperimentalObservation(
            id="B-1", sample_id="CAN-B", assay_id="ASSAY-02", batch_id="B1",
            raw_measurement=15.0, original_units="U/mg"
        )
    ]
    with pytest.raises(IncomparableAssaysError):
        compare_candidates(obs_a, obs_b_diff_assay)

    obs_b_diff_units = [
        ExperimentalObservation(
            id="B-2", sample_id="CAN-B", assay_id="ASSAY-01", batch_id="B1",
            raw_measurement=15.0, original_units="mOD/min"
        )
    ]
    with pytest.raises(IncompatibleUnitsError):
        compare_candidates(obs_a, obs_b_diff_units)


def test_statistical_comparison_welch_and_effect_size():
    # Two distinct groups with known difference
    obs_a = [
        ExperimentalObservation(
            id=f"A-{i}", sample_id="CAN-A", assay_id="A1", batch_id="B1",
            raw_measurement=v, original_units="U/mg"
        )
        for i, v in enumerate([10.0, 10.5, 9.5, 10.2])
    ]
    obs_b = [
        ExperimentalObservation(
            id=f"B-{i}", sample_id="CAN-B", assay_id="A1", batch_id="B1",
            raw_measurement=v, original_units="U/mg"
        )
        for i, v in enumerate([20.0, 20.5, 19.5, 20.2])
    ]

    res = compare_candidates(obs_a, obs_b, name_a="Group A", name_b="Group B")
    assert math.isclose(res.mean_a, 10.05)
    assert math.isclose(res.mean_b, 20.05)
    assert res.mean_diff < 0
    assert res.is_statistically_significant is True
    assert res.cohens_d is not None and abs(res.cohens_d) > 2.0
    assert res.cliffs_delta == -1.0


def test_benjamini_hochberg_correction():
    raw_p = [0.01, 0.04, 0.03, 0.001]
    adj_p = adjust_pvalues_bh(raw_p)
    assert len(adj_p) == 4
    # Check monotonicity
    for i in range(len(raw_p)):
        assert adj_p[i] >= raw_p[i]
        assert adj_p[i] <= 1.0


def test_bootstrap_reproducibility():
    vals = [5.0, 6.0, 7.0, 8.0, 9.0]
    ci1_low, ci1_high = bootstrap_mean_ci(vals, random_seed=42)
    ci2_low, ci2_high = bootstrap_mean_ci(vals, random_seed=42)
    assert math.isclose(ci1_low, ci2_low)
    assert math.isclose(ci1_high, ci2_high)
    assert ci1_low < 7.0 < ci1_high
