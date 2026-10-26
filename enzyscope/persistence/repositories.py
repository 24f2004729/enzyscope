"""
Repository layer providing data access and transformation between
SQLAlchemy ORM models and validated Pydantic domain entities.
"""

from typing import List, Optional
import hashlib
from sqlalchemy.orm import Session
from sqlalchemy import func

from enzyscope.domain.entities import (
    AnalysisRun,
    AssayDefinition,
    EnzymeCandidate,
    ExperimentalObservation,
    Variant,
)
from enzyscope.domain.enums import (
    ControlRole,
    MeasurementType,
    NormalizationMethod,
    OptimizationDirection,
    ReplicateSemantics,
    ReplicateType,
    ValidationStatus,
)
from enzyscope.persistence.models import (
    AnalysisRunModel,
    AssayModel,
    CandidateModel,
    ObservationModel,
    VariantModel,
)


def _to_candidate_entity(model: CandidateModel) -> EnzymeCandidate:
    return EnzymeCandidate(
        id=model.id,
        name=model.name,
        sequence_id=model.sequence_id,
        organism=model.organism,
        sequence=model.sequence,
        sequence_checksum=model.sequence_checksum,
        sequence_length=model.sequence_length,
        annotations=model.annotations or {},
        evidence_references=model.evidence_references or [],
        created_at=model.created_at,
        provenance=model.provenance or {},
        notes=model.notes,
        is_demo=model.is_demo,
    )


def _to_variant_entity(model: VariantModel) -> Variant:
    return Variant(
        id=model.id,
        parent_candidate_id=model.parent_candidate_id,
        variant_label=model.variant_label,
        reference_sequence=model.reference_sequence,
        variant_sequence=model.variant_sequence,
        mutation_description=model.mutation_description,
        mutation_coordinate_system=model.mutation_coordinate_system,
        sequence_checksum=model.sequence_checksum,
        evidence_source=model.evidence_source,
        provenance=model.provenance or {},
        is_demo=model.is_demo,
    )


def _to_assay_entity(model: AssayModel) -> AssayDefinition:
    return AssayDefinition(
        id=model.id,
        name=model.name,
        measurement_type=MeasurementType(model.measurement_type),
        measurement_units=model.measurement_units,
        desirable_direction=OptimizationDirection(model.desirable_direction),
        target_min=model.target_min,
        target_max=model.target_max,
        default_normalization=NormalizationMethod(model.default_normalization),
        control_definitions=model.control_definitions or {},
        replicate_semantics=ReplicateSemantics(model.replicate_semantics),
        validity_criteria=model.validity_criteria or {},
        methodology_reference=model.methodology_reference,
        version=model.version,
        created_at=model.created_at,
    )


def _to_observation_entity(model: ObservationModel) -> ExperimentalObservation:
    return ExperimentalObservation(
        id=model.id,
        candidate_id=model.candidate_id,
        variant_id=model.variant_id,
        assay_id=model.assay_id,
        batch_id=model.batch_id,
        sample_id=model.sample_id,
        replicate_id=model.replicate_id,
        replicate_type=ReplicateType(model.replicate_type),
        raw_measurement=model.raw_measurement,
        original_units=model.original_units,
        normalized_measurement=model.normalized_measurement,
        normalized_units=model.normalized_units,
        normalization_method=model.normalization_method,
        timestamp=model.timestamp,
        control_role=ControlRole(model.control_role),
        source_file=model.source_file,
        source_row=model.source_row,
        validation_status=ValidationStatus(model.validation_status),
        validation_flags=model.validation_flags or [],
        is_excluded=model.is_excluded,
        exclusion_reason=model.exclusion_reason,
        provenance_metadata=model.provenance_metadata or {},
        is_demo=model.is_demo,
    )


def _to_analysis_run_entity(model: AnalysisRunModel) -> AnalysisRun:
    return AnalysisRun(
        id=model.id,
        name=model.name,
        software_version=model.software_version,
        configuration=model.configuration or {},
        dataset_checksum=model.dataset_checksum,
        created_at=model.created_at,
        included_observation_count=model.included_observation_count,
        excluded_observation_count=model.excluded_observation_count,
        exclusion_reasons=model.exclusion_reasons or {},
        results_summary=model.results_summary or {},
        warnings=model.warnings or [],
    )


class CandidateRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, candidate: EnzymeCandidate) -> EnzymeCandidate:
        model = CandidateModel(
            id=candidate.id,
            name=candidate.name,
            sequence_id=candidate.sequence_id,
            organism=candidate.organism,
            sequence=candidate.sequence,
            sequence_checksum=candidate.sequence_checksum,
            sequence_length=candidate.sequence_length,
            annotations=candidate.annotations,
            evidence_references=candidate.evidence_references,
            created_at=candidate.created_at,
            provenance=candidate.provenance,
            notes=candidate.notes,
            is_demo=candidate.is_demo,
        )
        self.session.add(model)
        self.session.flush()
        return _to_candidate_entity(model)

    def get(self, candidate_id: str) -> Optional[EnzymeCandidate]:
        model = self.session.query(CandidateModel).filter_by(id=candidate_id).first()
        return _to_candidate_entity(model) if model else None

    def list_all(self) -> List[EnzymeCandidate]:
        models = self.session.query(CandidateModel).order_by(CandidateModel.name).all()
        return [_to_candidate_entity(m) for m in models]

    def count(self) -> int:
        return self.session.query(func.count(CandidateModel.id)).scalar() or 0

    def delete(self, candidate_id: str) -> bool:
        model = self.session.query(CandidateModel).filter_by(id=candidate_id).first()
        if model:
            self.session.delete(model)
            self.session.flush()
            return True
        return False


class VariantRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, variant: Variant) -> Variant:
        model = VariantModel(
            id=variant.id,
            parent_candidate_id=variant.parent_candidate_id,
            variant_label=variant.variant_label,
            reference_sequence=variant.reference_sequence,
            variant_sequence=variant.variant_sequence,
            mutation_description=variant.mutation_description,
            mutation_coordinate_system=variant.mutation_coordinate_system,
            sequence_checksum=variant.sequence_checksum,
            evidence_source=variant.evidence_source,
            provenance=variant.provenance,
            is_demo=variant.is_demo,
        )
        self.session.add(model)
        self.session.flush()
        return _to_variant_entity(model)

    def get(self, variant_id: str) -> Optional[Variant]:
        model = self.session.query(VariantModel).filter_by(id=variant_id).first()
        return _to_variant_entity(model) if model else None

    def list_by_parent(self, parent_id: str) -> List[Variant]:
        models = self.session.query(VariantModel).filter_by(parent_candidate_id=parent_id).all()
        return [_to_variant_entity(m) for m in models]

    def list_all(self) -> List[Variant]:
        models = self.session.query(VariantModel).all()
        return [_to_variant_entity(m) for m in models]

    def count(self) -> int:
        return self.session.query(func.count(VariantModel.id)).scalar() or 0


class AssayRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, assay: AssayDefinition) -> AssayDefinition:
        model = AssayModel(
            id=assay.id,
            name=assay.name,
            measurement_type=assay.measurement_type.value,
            measurement_units=assay.measurement_units,
            desirable_direction=assay.desirable_direction.value,
            target_min=assay.target_min,
            target_max=assay.target_max,
            default_normalization=assay.default_normalization.value,
            control_definitions=assay.control_definitions,
            replicate_semantics=assay.replicate_semantics.value,
            validity_criteria=assay.validity_criteria,
            methodology_reference=assay.methodology_reference,
            version=assay.version,
            created_at=assay.created_at,
        )
        self.session.add(model)
        self.session.flush()
        return _to_assay_entity(model)

    def get(self, assay_id: str) -> Optional[AssayDefinition]:
        model = self.session.query(AssayModel).filter_by(id=assay_id).first()
        return _to_assay_entity(model) if model else None

    def list_all(self) -> List[AssayDefinition]:
        models = self.session.query(AssayModel).all()
        return [_to_assay_entity(m) for m in models]

    def count(self) -> int:
        return self.session.query(func.count(AssayModel.id)).scalar() or 0


class ObservationRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, obs: ExperimentalObservation) -> ExperimentalObservation:
        model = ObservationModel(
            id=obs.id,
            candidate_id=obs.candidate_id,
            variant_id=obs.variant_id,
            assay_id=obs.assay_id,
            batch_id=obs.batch_id,
            sample_id=obs.sample_id,
            replicate_id=obs.replicate_id,
            replicate_type=obs.replicate_type.value,
            raw_measurement=obs.raw_measurement,
            original_units=obs.original_units,
            normalized_measurement=obs.normalized_measurement,
            normalized_units=obs.normalized_units,
            normalization_method=obs.normalization_method,
            timestamp=obs.timestamp,
            control_role=obs.control_role.value,
            source_file=obs.source_file,
            source_row=obs.source_row,
            validation_status=obs.validation_status.value,
            validation_flags=obs.validation_flags,
            is_excluded=obs.is_excluded,
            exclusion_reason=obs.exclusion_reason,
            provenance_metadata=obs.provenance_metadata,
            is_demo=obs.is_demo,
        )
        self.session.add(model)
        self.session.flush()
        return _to_observation_entity(model)

    def bulk_add(self, observations: List[ExperimentalObservation]) -> int:
        models = [
            ObservationModel(
                id=obs.id,
                candidate_id=obs.candidate_id,
                variant_id=obs.variant_id,
                assay_id=obs.assay_id,
                batch_id=obs.batch_id,
                sample_id=obs.sample_id,
                replicate_id=obs.replicate_id,
                replicate_type=obs.replicate_type.value,
                raw_measurement=obs.raw_measurement,
                original_units=obs.original_units,
                normalized_measurement=obs.normalized_measurement,
                normalized_units=obs.normalized_units,
                normalization_method=obs.normalization_method,
                timestamp=obs.timestamp,
                control_role=obs.control_role.value,
                source_file=obs.source_file,
                source_row=obs.source_row,
                validation_status=obs.validation_status.value,
                validation_flags=obs.validation_flags,
                is_excluded=obs.is_excluded,
                exclusion_reason=obs.exclusion_reason,
                provenance_metadata=obs.provenance_metadata,
                is_demo=obs.is_demo,
            )
            for obs in observations
        ]
        self.session.bulk_save_objects(models)
        self.session.flush()
        return len(models)

    def list_by_assay(self, assay_id: str, include_excluded: bool = True) -> List[ExperimentalObservation]:
        q = self.session.query(ObservationModel).filter_by(assay_id=assay_id)
        if not include_excluded:
            q = q.filter_by(is_excluded=False)
        return [_to_observation_entity(m) for m in q.all()]

    def list_by_candidate(self, candidate_id: str) -> List[ExperimentalObservation]:
        models = self.session.query(ObservationModel).filter_by(candidate_id=candidate_id).all()
        return [_to_observation_entity(m) for m in models]

    def list_all(self, include_excluded: bool = True) -> List[ExperimentalObservation]:
        q = self.session.query(ObservationModel)
        if not include_excluded:
            q = q.filter_by(is_excluded=False)
        return [_to_observation_entity(m) for m in q.all()]

    def count(self) -> int:
        return self.session.query(func.count(ObservationModel.id)).scalar() or 0

    def count_review_needed(self) -> int:
        return self.session.query(func.count(ObservationModel.id)).filter(
            (ObservationModel.validation_status == ValidationStatus.VALID_FLAGGED.value) |
            (ObservationModel.is_excluded == True)
        ).scalar() or 0

    def set_exclusion(self, obs_id: str, is_excluded: bool, reason: Optional[str] = None) -> bool:
        model = self.session.query(ObservationModel).filter_by(id=obs_id).first()
        if model:
            model.is_excluded = is_excluded
            model.exclusion_reason = reason if is_excluded else None
            self.session.flush()
            return True
        return False

    def update_normalized_values(self, obs_id: str, normalized_val: float, norm_units: str, norm_method: str) -> bool:
        model = self.session.query(ObservationModel).filter_by(id=obs_id).first()
        if model:
            model.normalized_measurement = normalized_val
            model.normalized_units = norm_units
            model.normalization_method = norm_method
            self.session.flush()
            return True
        return False

    def compute_dataset_checksum(self) -> str:
        """Computes deterministic SHA-256 of sorted observation IDs and raw measurements."""
        rows = (
            self.session.query(ObservationModel.id, ObservationModel.raw_measurement)
            .order_by(ObservationModel.id)
            .all()
        )
        content = ";".join(f"{r[0]}:{r[1]:.6f}" for r in rows)
        return hashlib.sha256(content.encode("utf-8")).hexdigest()


class AnalysisRunRepository:
    def __init__(self, session: Session):
        self.session = session

    def add(self, run: AnalysisRun) -> AnalysisRun:
        model = AnalysisRunModel(
            id=run.id,
            name=run.name,
            software_version=run.software_version,
            configuration=run.configuration,
            dataset_checksum=run.dataset_checksum,
            created_at=run.created_at,
            included_observation_count=run.included_observation_count,
            excluded_observation_count=run.excluded_observation_count,
            exclusion_reasons=run.exclusion_reasons,
            results_summary=run.results_summary,
            warnings=run.warnings,
        )
        self.session.add(model)
        self.session.flush()
        return _to_analysis_run_entity(model)

    def get(self, run_id: str) -> Optional[AnalysisRun]:
        model = self.session.query(AnalysisRunModel).filter_by(id=run_id).first()
        return _to_analysis_run_entity(model) if model else None

    def list_all(self) -> List[AnalysisRun]:
        models = self.session.query(AnalysisRunModel).order_by(AnalysisRunModel.created_at.desc()).all()
        return [_to_analysis_run_entity(m) for m in models]
