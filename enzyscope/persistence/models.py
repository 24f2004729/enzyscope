"""
SQLAlchemy ORM models for EnzyScope persistence.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class CandidateModel(Base):
    __tablename__ = "candidates"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    sequence_id = Column(String(128), nullable=True)
    organism = Column(String(255), nullable=True)
    sequence = Column(Text, nullable=False)
    sequence_checksum = Column(String(64), nullable=False, index=True)
    sequence_length = Column(Integer, nullable=False)
    annotations = Column(JSON, default=dict)
    evidence_references = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    provenance = Column(JSON, default=dict)
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)

    variants = relationship("VariantModel", back_populates="parent_candidate", cascade="all, delete-orphan")
    observations = relationship("ObservationModel", back_populates="candidate")


class VariantModel(Base):
    __tablename__ = "variants"

    id = Column(String(64), primary_key=True, index=True)
    parent_candidate_id = Column(String(64), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_label = Column(String(128), nullable=False, index=True)
    reference_sequence = Column(Text, nullable=False)
    variant_sequence = Column(Text, nullable=False)
    mutation_description = Column(String(255), nullable=False)
    mutation_coordinate_system = Column(String(64), default="1-based biological")
    sequence_checksum = Column(String(64), nullable=False, index=True)
    evidence_source = Column(String(128), default="computational_design")
    provenance = Column(JSON, default=dict)
    is_demo = Column(Boolean, default=False, nullable=False)

    parent_candidate = relationship("CandidateModel", back_populates="variants")
    observations = relationship("ObservationModel", back_populates="variant")


class AssayModel(Base):
    __tablename__ = "assays"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    measurement_type = Column(String(64), nullable=False)
    measurement_units = Column(String(64), nullable=False)
    desirable_direction = Column(String(64), default="higher_is_better")
    target_min = Column(Float, nullable=True)
    target_max = Column(Float, nullable=True)
    default_normalization = Column(String(64), default="raw")
    control_definitions = Column(JSON, default=dict)
    replicate_semantics = Column(String(64), default="biological_and_technical")
    validity_criteria = Column(JSON, default=dict)
    methodology_reference = Column(Text, nullable=True)
    version = Column(String(32), default="1.0")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    observations = relationship("ObservationModel", back_populates="assay")


class ObservationModel(Base):
    __tablename__ = "observations"

    id = Column(String(64), primary_key=True, index=True)
    candidate_id = Column(String(64), ForeignKey("candidates.id", ondelete="SET NULL"), nullable=True, index=True)
    variant_id = Column(String(64), ForeignKey("variants.id", ondelete="SET NULL"), nullable=True, index=True)
    assay_id = Column(String(64), ForeignKey("assays.id", ondelete="CASCADE"), nullable=False, index=True)
    batch_id = Column(String(64), nullable=False, index=True)
    sample_id = Column(String(128), nullable=False, index=True)
    replicate_id = Column(String(64), nullable=False)
    replicate_type = Column(String(32), default="technical")
    raw_measurement = Column(Float, nullable=False)
    original_units = Column(String(64), nullable=False)
    normalized_measurement = Column(Float, nullable=True)
    normalized_units = Column(String(64), nullable=True)
    normalization_method = Column(String(64), nullable=True)
    timestamp = Column(DateTime, nullable=True)
    control_role = Column(String(64), default="sample", index=True)
    source_file = Column(String(255), nullable=True)
    source_row = Column(Integer, nullable=True)
    validation_status = Column(String(32), default="valid_accepted", index=True)
    validation_flags = Column(JSON, default=list)
    is_excluded = Column(Boolean, default=False, index=True)
    exclusion_reason = Column(String(255), nullable=True)
    provenance_metadata = Column(JSON, default=dict)
    is_demo = Column(Boolean, default=False, nullable=False)

    candidate = relationship("CandidateModel", back_populates="observations")
    variant = relationship("VariantModel", back_populates="observations")
    assay = relationship("AssayModel", back_populates="observations")

    __table_args__ = (
        Index("ix_obs_lookup", "assay_id", "batch_id", "sample_id"),
    )


class AnalysisRunModel(Base):
    __tablename__ = "analysis_runs"

    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    software_version = Column(String(32), default="1.0.0")
    configuration = Column(JSON, default=dict)
    dataset_checksum = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    included_observation_count = Column(Integer, default=0)
    excluded_observation_count = Column(Integer, default=0)
    exclusion_reasons = Column(JSON, default=dict)
    results_summary = Column(JSON, default=dict)
    warnings = Column(JSON, default=list)
