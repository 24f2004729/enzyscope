"""
Assay normalization engine.
Performs explicit, traceable normalizations without mutating raw observations.
Records parameters, control values, and warning metadata.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from pydantic import BaseModel, Field

from enzyscope.domain.entities import ExperimentalObservation
from enzyscope.domain.enums import ControlRole, NormalizationMethod
from enzyscope.domain.exceptions import FailedControlsError


class NormalizationResult(BaseModel):
    observation_id: str
    original_raw: float
    original_units: str
    normalized_value: float
    normalized_units: str
    method: NormalizationMethod
    control_values_used: Dict[str, float] = Field(default_factory=dict)
    formula: str
    warnings: List[str] = Field(default_factory=list)


def normalize_observations(
    observations: List[ExperimentalObservation],
    method: NormalizationMethod,
    reference_role: ControlRole = ControlRole.REFERENCE_CANDIDATE,
) -> Tuple[List[ExperimentalObservation], List[NormalizationResult]]:
    """
    Applies specified normalization per batch.
    Returns (updated_observations, normalization_records).
    Raw measurements are preserved intact.
    """
    if method == NormalizationMethod.RAW:
        # No transformation
        records = []
        for obs in observations:
            records.append(
                NormalizationResult(
                    observation_id=obs.id,
                    original_raw=obs.raw_measurement,
                    original_units=obs.original_units,
                    normalized_value=obs.raw_measurement,
                    normalized_units=obs.original_units,
                    method=NormalizationMethod.RAW,
                    formula="y = raw",
                )
            )
        return observations, records

    # Partition by batch_id
    batch_map: Dict[str, List[ExperimentalObservation]] = {}
    for obs in observations:
        batch_map.setdefault(obs.batch_id, []).append(obs)

    all_updated: List[ExperimentalObservation] = []
    all_records: List[NormalizationResult] = []

    for batch_id, batch_obs in batch_map.items():
        # Identify controls in this batch
        blanks = [o.raw_measurement for o in batch_obs if o.control_role == ControlRole.BLANK and not o.is_excluded]
        ref_controls = [o.raw_measurement for o in batch_obs if o.control_role == reference_role and not o.is_excluded]
        
        # If no explicit reference controls found, fall back to POSITIVE_CONTROL
        if not ref_controls and reference_role == ControlRole.REFERENCE_CANDIDATE:
            ref_controls = [o.raw_measurement for o in batch_obs if o.control_role == ControlRole.POSITIVE_CONTROL and not o.is_excluded]

        mean_blank = float(np.mean(blanks)) if blanks else 0.0
        mean_ref = float(np.mean(ref_controls)) if ref_controls else None

        for obs in batch_obs:
            warnings: List[str] = []
            ctrl_dict: Dict[str, float] = {}
            norm_val: float
            norm_units: str
            formula: str

            if method == NormalizationMethod.BLANK_SUBTRACTED:
                if not blanks:
                    warnings.append(f"No valid blank controls found in batch {batch_id}; zero subtracted.")
                norm_val = obs.raw_measurement - mean_blank
                norm_units = f"{obs.original_units} (blank-subtracted)"
                formula = f"y = raw - mean_blank ({mean_blank:.4f})"
                ctrl_dict["mean_blank"] = mean_blank

            elif method == NormalizationMethod.FOLD_CHANGE_CONTROL:
                if mean_ref is None or abs(mean_ref) < 1e-9:
                    warnings.append(f"Missing or zero reference control in batch {batch_id}. Fold-change undefined.")
                    norm_val = float("nan")
                    norm_units = "fold_change"
                    formula = "y = (raw - blank) / (ref - blank) [FAILED: missing ref]"
                else:
                    blank_adj_raw = obs.raw_measurement - mean_blank
                    blank_adj_ref = mean_ref - mean_blank
                    if abs(blank_adj_ref) < 1e-9:
                        warnings.append("Reference control after blank subtraction is near-zero.")
                        norm_val = float("nan")
                    else:
                        norm_val = float(blank_adj_raw / blank_adj_ref)
                    norm_units = "fold_change"
                    formula = f"y = (raw - {mean_blank:.4f}) / ({mean_ref:.4f} - {mean_blank:.4f})"
                    ctrl_dict["mean_blank"] = mean_blank
                    ctrl_dict["mean_reference"] = mean_ref

            elif method == NormalizationMethod.PERCENT_OF_CONTROL:
                if mean_ref is None or abs(mean_ref) < 1e-9:
                    warnings.append(f"Missing or zero reference control in batch {batch_id}.")
                    norm_val = float("nan")
                    norm_units = "%"
                    formula = "y = 100 * (raw - blank) / (ref - blank) [FAILED: missing ref]"
                else:
                    blank_adj_raw = obs.raw_measurement - mean_blank
                    blank_adj_ref = mean_ref - mean_blank
                    if abs(blank_adj_ref) < 1e-9:
                        warnings.append("Reference control after blank subtraction is near-zero.")
                        norm_val = float("nan")
                    else:
                        norm_val = float((blank_adj_raw / blank_adj_ref) * 100.0)
                    norm_units = "%"
                    formula = f"y = 100 * (raw - {mean_blank:.4f}) / ({mean_ref:.4f} - {mean_blank:.4f})"
                    ctrl_dict["mean_blank"] = mean_blank
                    ctrl_dict["mean_reference"] = mean_ref

            elif method == NormalizationMethod.Z_SCORE:
                all_raws = np.array([o.raw_measurement for o in batch_obs if not o.is_excluded])
                batch_mean = float(np.mean(all_raws)) if len(all_raws) > 0 else 0.0
                batch_std = float(np.std(all_raws, ddof=1)) if len(all_raws) > 1 else 0.0
                if batch_std < 1e-9:
                    warnings.append(f"Zero standard deviation in batch {batch_id}; z-score undefined.")
                    norm_val = 0.0
                else:
                    norm_val = float((obs.raw_measurement - batch_mean) / batch_std)
                norm_units = "z-score"
                formula = f"y = (raw - {batch_mean:.4f}) / {batch_std:.4f}"
                ctrl_dict["batch_mean"] = batch_mean
                ctrl_dict["batch_std"] = batch_std

            else:
                norm_val = obs.raw_measurement
                norm_units = obs.original_units
                formula = "y = raw"

            # Create updated domain entity copy
            updated_obs = obs.model_copy(
                update={
                    "normalized_measurement": None if np.isnan(norm_val) else norm_val,
                    "normalized_units": norm_units,
                    "normalization_method": method.value,
                }
            )
            all_updated.append(updated_obs)

            all_records.append(
                NormalizationResult(
                    observation_id=obs.id,
                    original_raw=obs.raw_measurement,
                    original_units=obs.original_units,
                    normalized_value=norm_val,
                    normalized_units=norm_units,
                    method=method,
                    control_values_used=ctrl_dict,
                    formula=formula,
                    warnings=warnings,
                )
            )

    return all_updated, all_records
