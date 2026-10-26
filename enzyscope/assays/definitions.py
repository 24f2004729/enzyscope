"""
Pre-defined scientific assay protocols and validity standards.
"""

from enzyscope.domain.entities import AssayDefinition
from enzyscope.domain.enums import (
    MeasurementType,
    NormalizationMethod,
    OptimizationDirection,
    ReplicateSemantics,
)


def get_standard_assay_catalog() -> list[AssayDefinition]:
    """Returns standard assay definitions calibrated to realistic biochemical protocols."""
    return [
        AssayDefinition(
            id="ASSAY-ESTERASE-01",
            name="p-Nitrophenyl Butyrate (p-NPB) Hydrolysis Rate",
            measurement_type=MeasurementType.INITIAL_VELOCITY,
            measurement_units="umol/min/mg",
            desirable_direction=OptimizationDirection.HIGHER_IS_BETTER,
            default_normalization=NormalizationMethod.FOLD_CHANGE_CONTROL,
            replicate_semantics=ReplicateSemantics.BIOLOGICAL_AND_TECHNICAL,
            validity_criteria={
                "max_blank_signal": 0.05,
                "min_signal_to_noise": 3.0,
                "max_control_cv": 0.20,
            },
            methodology_reference="Standard spectrophotometric assay at 405 nm, pH 7.5, 30°C.",
            version="1.0",
        ),
        AssayDefinition(
            id="ASSAY-THERMAL-01",
            name="Apparent Melting Temperature (Tm)",
            measurement_type=MeasurementType.THERMOSTABILITY_TM,
            measurement_units="°C",
            desirable_direction=OptimizationDirection.HIGHER_IS_BETTER,
            default_normalization=NormalizationMethod.RAW,
            replicate_semantics=ReplicateSemantics.BIOLOGICAL_AND_TECHNICAL,
            validity_criteria={
                "min_tm_celsius": 30.0,
                "max_tm_celsius": 110.0,
                "max_replicate_sd": 1.5,
            },
            methodology_reference="Differential scanning fluorimetry (DSF / thermal shift assay) with SYPRO Orange.",
            version="1.0",
        ),
        AssayDefinition(
            id="ASSAY-CONVERSION-01",
            name="24-Hour Preparative Biocatalytic Conversion",
            measurement_type=MeasurementType.CONVERSION_PERCENT,
            measurement_units="%",
            desirable_direction=OptimizationDirection.HIGHER_IS_BETTER,
            target_min=0.0,
            target_max=100.0,
            default_normalization=NormalizationMethod.RAW,
            replicate_semantics=ReplicateSemantics.INDEPENDENT_BIOLOGICAL,
            validity_criteria={
                "min_positive_control_conversion": 50.0,
                "max_negative_control_conversion": 2.0,
            },
            methodology_reference="HPLC reverse-phase substrate-to-product quantification at 24h.",
            version="1.0",
        ),
    ]
