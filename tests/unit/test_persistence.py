"""
Unit tests for data persistence, entity validation, and repository operations.
"""

import pytest
from sqlalchemy import create_engine
from enzyscope.domain.entities import (
    EnzymeCandidate,
    Variant,
    AssayDefinition,
    ExperimentalObservation,
    compute_sha256,
)
from enzyscope.domain.enums import (
    MeasurementType,
    OptimizationDirection,
    ReplicateType,
    ControlRole,
    ValidationStatus,
)
from enzyscope.persistence.models import Base
from enzyscope.persistence.repositories import (
    CandidateRepository,
    VariantRepository,
    AssayRepository,
    ObservationRepository,
)
from enzyscope.persistence.database import get_session_factory


@pytest.fixture
def in_memory_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = get_session_factory(engine)
    session = session_factory()
    yield session
    session.close()


def test_candidate_creation_and_checksum():
    cand = EnzymeCandidate(
        id="CAN-001",
        name="Thermostable Lipase A",
        sequence="  MKTIIALSYIFCLVFA  ",
    )
    assert cand.sequence == "MKTIIALSYIFCLVFA"
    assert cand.sequence_length == 16
    assert cand.sequence_checksum == compute_sha256("MKTIIALSYIFCLVFA")


def test_candidate_persistence(in_memory_db):
    repo = CandidateRepository(in_memory_db)
    cand = EnzymeCandidate(
        id="CAN-001",
        name="Lipase A",
        sequence="MKALIV",
        organism="Bacillus subtilis",
    )
    repo.add(cand)
    in_memory_db.commit()

    retrieved = repo.get("CAN-001")
    assert retrieved is not None
    assert retrieved.name == "Lipase A"
    assert retrieved.sequence_length == 6
    assert repo.count() == 1


def test_variant_persistence(in_memory_db):
    cand_repo = CandidateRepository(in_memory_db)
    var_repo = VariantRepository(in_memory_db)

    cand = EnzymeCandidate(id="CAN-001", name="Lipase WT", sequence="MKALIV")
    cand_repo.add(cand)

    var = Variant(
        id="VAR-001",
        parent_candidate_id="CAN-001",
        variant_label="A3G",
        reference_sequence="MKALIV",
        variant_sequence="MKGLIV",
        mutation_description="A3G",
    )
    var_repo.add(var)
    in_memory_db.commit()

    assert var_repo.count() == 1
    vars_for_cand = var_repo.list_by_parent("CAN-001")
    assert len(vars_for_cand) == 1
    assert vars_for_cand[0].variant_label == "A3G"


def test_observation_persistence_and_checksum(in_memory_db):
    cand_repo = CandidateRepository(in_memory_db)
    assay_repo = AssayRepository(in_memory_db)
    obs_repo = ObservationRepository(in_memory_db)

    cand = EnzymeCandidate(id="CAN-001", name="Lipase WT", sequence="MKALIV")
    cand_repo.add(cand)

    assay = AssayDefinition(
        id="ASSAY-001",
        name="Esterase Rate",
        measurement_type=MeasurementType.INITIAL_VELOCITY,
        measurement_units="U/mg",
        desirable_direction=OptimizationDirection.HIGHER_IS_BETTER,
    )
    assay_repo.add(assay)

    obs1 = ExperimentalObservation(
        id="OBS-001",
        candidate_id="CAN-001",
        assay_id="ASSAY-001",
        batch_id="BATCH-01",
        sample_id="SAMPLE-A",
        replicate_id="rep_1",
        raw_measurement=12.5,
        original_units="U/mg",
    )
    obs2 = ExperimentalObservation(
        id="OBS-002",
        candidate_id="CAN-001",
        assay_id="ASSAY-001",
        batch_id="BATCH-01",
        sample_id="SAMPLE-A",
        replicate_id="rep_2",
        raw_measurement=13.0,
        original_units="U/mg",
    )
    obs_repo.bulk_add([obs1, obs2])
    in_memory_db.commit()

    assert obs_repo.count() == 2
    checksum = obs_repo.compute_dataset_checksum()
    assert isinstance(checksum, str)
    assert len(checksum) == 64
