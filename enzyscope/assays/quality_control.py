"""
Quality control diagnostics, control validation, and non-destructive outlier detection.
"""

from collections import defaultdict
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from pydantic import BaseModel, Field

from enzyscope.domain.entities import AssayDefinition, ExperimentalObservation
from enzyscope.domain.enums import ControlRole


class OutlierDiagnostic(BaseModel):
    observation_id: str
    sample_id: str
    batch_id: str
    raw_measurement: float
    method_used: str  # "IQR" or "MODIFIED_Z_SCORE"
    statistic_value: float
    threshold: float
    reason: str
    mean_with_outlier: float
    mean_without_outlier: float
    percent_shift_if_excluded: float


class ControlQualityReport(BaseModel):
    assay_id: str
    batch_id: str
    is_valid: bool
    blank_mean: Optional[float] = None
    blank_cv: Optional[float] = None
    positive_mean: Optional[float] = None
    positive_cv: Optional[float] = None
    signal_to_noise: Optional[float] = None
    issues: List[str] = Field(default_factory=list)
    passed_checks: List[str] = Field(default_factory=list)


def detect_outliers_iqr(
    observations: List[ExperimentalObservation],
    iqr_multiplier: float = 1.5,
) -> List[OutlierDiagnostic]:
    """
    Detects outliers within sample replicate groups using Tukey's IQR rule.
    Only evaluates groups with n >= 4 replicates.
    """
    sample_map: Dict[Tuple[str, str], List[ExperimentalObservation]] = defaultdict(list)
    for obs in observations:
        if not obs.is_excluded:
            sample_map[(obs.batch_id, obs.sample_id)].append(obs)

    diagnostics: List[OutlierDiagnostic] = []

    for (batch_id, sample_id), group in sample_map.items():
        if len(group) < 4:
            continue  # IQR is underpowered and unreliable for n < 4

        vals = np.array([o.raw_measurement for o in group], dtype=float)
        q25, q75 = np.percentile(vals, [25, 75])
        iqr = q75 - q25

        if iqr <= 1e-9:
            continue  # Zero variance

        lower_bound = q25 - (iqr_multiplier * iqr)
        upper_bound = q75 + (iqr_multiplier * iqr)
        group_mean = float(np.mean(vals))

        for obs in group:
            v = obs.raw_measurement
            if v < lower_bound or v > upper_bound:
                # Calculate mean without this observation
                without = [o.raw_measurement for o in group if o.id != obs.id]
                mean_without = float(np.mean(without))
                shift = ((group_mean - mean_without) / mean_without * 100.0) if abs(mean_without) > 1e-9 else 0.0

                reason = f"Value {v:.3f} outside [{lower_bound:.3f}, {upper_bound:.3f}] (Q1={q25:.3f}, Q3={q75:.3f})"
                diagnostics.append(
                    OutlierDiagnostic(
                        observation_id=obs.id,
                        sample_id=sample_id,
                        batch_id=batch_id,
                        raw_measurement=v,
                        method_used="IQR_1.5",
                        statistic_value=float(abs(v - group_mean) / iqr),
                        threshold=iqr_multiplier,
                        reason=reason,
                        mean_with_outlier=group_mean,
                        mean_without_outlier=mean_without,
                        percent_shift_if_excluded=round(shift, 2),
                    )
                )

    return diagnostics


def detect_outliers_modified_zscore(
    observations: List[ExperimentalObservation],
    threshold: float = 3.5,
) -> List[OutlierDiagnostic]:
    """
    Detects outliers using Boris Iglewicz and David Hoaglin's Modified Z-Score:
    M_i = 0.6745 * |x_i - median| / MAD.
    Recommended for small-to-medium sample sizes with n >= 3.
    """
    sample_map: Dict[Tuple[str, str], List[ExperimentalObservation]] = defaultdict(list)
    for obs in observations:
        if not obs.is_excluded:
            sample_map[(obs.batch_id, obs.sample_id)].append(obs)

    diagnostics: List[OutlierDiagnostic] = []

    for (batch_id, sample_id), group in sample_map.items():
        if len(group) < 3:
            continue

        vals = np.array([o.raw_measurement for o in group], dtype=float)
        med = float(np.median(vals))
        mad = float(np.median(np.abs(vals - med)))

        if mad <= 1e-9:
            continue

        group_mean = float(np.mean(vals))

        for obs in group:
            v = obs.raw_measurement
            mod_z = 0.6745 * abs(v - med) / mad
            if mod_z > threshold:
                without = [o.raw_measurement for o in group if o.id != obs.id]
                mean_without = float(np.mean(without))
                shift = ((group_mean - mean_without) / mean_without * 100.0) if abs(mean_without) > 1e-9 else 0.0

                reason = f"Modified Z-Score {mod_z:.2f} > threshold {threshold:.2f} (median={med:.3f}, MAD={mad:.3f})"
                diagnostics.append(
                    OutlierDiagnostic(
                        observation_id=obs.id,
                        sample_id=sample_id,
                        batch_id=batch_id,
                        raw_measurement=v,
                        method_used="MODIFIED_Z_SCORE",
                        statistic_value=round(mod_z, 3),
                        threshold=threshold,
                        reason=reason,
                        mean_with_outlier=group_mean,
                        mean_without_outlier=mean_without,
                        percent_shift_if_excluded=round(shift, 2),
                    )
                )

    return diagnostics


def validate_batch_controls(
    observations: List[ExperimentalObservation],
    assay: AssayDefinition,
) -> Dict[str, ControlQualityReport]:
    """
    Evaluates whether experimental controls meet assay validity criteria for each batch.
    """
    criteria = assay.validity_criteria or {}
    max_blank = criteria.get("max_blank_signal", 0.10)
    min_snr = criteria.get("min_signal_to_noise", 3.0)
    max_cv = criteria.get("max_control_cv", 0.25)

    batch_obs_map: Dict[str, List[ExperimentalObservation]] = defaultdict(list)
    for obs in observations:
        if not obs.is_excluded:
            batch_obs_map[obs.batch_id].append(obs)

    reports: Dict[str, ControlQualityReport] = {}

    for batch_id, obs_list in batch_obs_map.items():
        blanks = [o.raw_measurement for o in obs_list if o.control_role == ControlRole.BLANK]
        positives = [
            o.raw_measurement for o in obs_list
            if o.control_role in (ControlRole.POSITIVE_CONTROL, ControlRole.REFERENCE_CANDIDATE)
        ]

        issues: List[str] = []
        passed: List[str] = []

        mean_blank = float(np.mean(blanks)) if blanks else None
        blank_cv = float(np.std(blanks, ddof=1) / mean_blank) if blanks and len(blanks) > 1 and mean_blank and mean_blank > 1e-6 else None

        mean_pos = float(np.mean(positives)) if positives else None
        pos_cv = float(np.std(positives, ddof=1) / mean_pos) if positives and len(positives) > 1 and mean_pos and mean_pos > 1e-6 else None

        snr = None
        if mean_pos is not None and mean_blank is not None and mean_blank > 1e-9:
            snr = float(mean_pos / mean_blank)

        # 1. Blank signal check
        if mean_blank is not None:
            if mean_blank > max_blank:
                issues.append(f"Mean blank signal ({mean_blank:.4f}) exceeds threshold ({max_blank:.4f}).")
            else:
                passed.append(f"Blank signal ({mean_blank:.4f}) <= limit ({max_blank:.4f}).")
        else:
            issues.append("No valid blank control replicates found in batch.")

        # 2. Positive / Reference control checks
        if mean_pos is not None:
            passed.append(f"Positive/reference control present (mean={mean_pos:.4f}).")
            if pos_cv is not None:
                if pos_cv > max_cv:
                    issues.append(f"Positive control CV ({pos_cv:.2%}) exceeds tolerance ({max_cv:.2%}).")
                else:
                    passed.append(f"Positive control CV ({pos_cv:.2%}) within tolerance.")
        else:
            issues.append("No positive or reference controls present in batch.")

        # 3. SNR check
        if snr is not None:
            if snr < min_snr:
                issues.append(f"Signal-to-noise ratio ({snr:.2f}x) below required threshold ({min_snr:.2f}x).")
            else:
                passed.append(f"Signal-to-noise ratio ({snr:.2f}x) satisfies threshold ({min_snr:.2f}x).")

        is_valid = len(issues) == 0
        reports[batch_id] = ControlQualityReport(
            assay_id=assay.id,
            batch_id=batch_id,
            is_valid=is_valid,
            blank_mean=mean_blank,
            blank_cv=blank_cv,
            positive_mean=mean_pos,
            positive_cv=pos_cv,
            signal_to_noise=snr,
            issues=issues,
            passed_checks=passed,
        )

    return reports
