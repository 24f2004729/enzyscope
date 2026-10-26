"""
End-to-end integration tests verifying complete screening pipeline workflow.
"""

import io
import pandas as pd
import pytest
from sqlalchemy import create_engine

from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.assays.normalization import normalize_observations
from enzyscope.assays.replicate_analysis import summarize_all_replicates
from enzyscope.domain.entities import EnzymeCandidate
from enzyscope.domain.enums import NormalizationMethod, OptimizationDirection
from enzyscope.ingestion.column_mapping import ColumnMapping
from enzyscope.ingestion.validation import validate_and_transform_table
from enzyscope.persistence.database import get_session_factory
from enzyscope.persistence.models import Base
from enzyscope.persistence.repositories import (
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
)
from enzyscope.prioritization.evidence import build_candidate_evidence_profiles
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)
from enzyscope.reporting.summaries import generate_full_markdown_report


@pytest.fixture
def test_db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = get_session_factory(engine)
    session = session_factory()
    yield session
    session.close()


def test_complete_screening_pipeline(test_db_session):
    cand_repo = CandidateRepository(test_db_session)
    assay_repo = AssayRepository(test_db_session)
    obs_repo = ObservationRepository(test_db_session)

    # 1. Register candidate
    cand_wt = EnzymeCandidate(
        id="CAN-WT",
        name="Wild-Type Hydrolase",
        sequence="MKALIVLLAPGYGTEY",
    )
    cand_repo.add(cand_wt)

    # 2. Register assay
    assay = get_standard_assay_catalog()[0]
    assay_repo.add(assay)

    # 3. Ingest CSV screening observations
    csv_text = f"""sample_id,candidate_id,assay_id,batch_id,replicate_id,raw_measurement,units,control_role
CTRL-BLANK,,{assay.id},BATCH-01,rep_1,0.01,umol/min/mg,blank
CTRL-BLANK,,{assay.id},BATCH-01,rep_2,0.02,umol/min/mg,blank
CAN-WT,CAN-WT,{assay.id},BATCH-01,rep_1,45.0,umol/min/mg,sample
CAN-WT,CAN-WT,{assay.id},BATCH-01,rep_2,46.5,umol/min/mg,sample
CAN-WT,CAN-WT,{assay.id},BATCH-01,rep_3,44.8,umol/min/mg,sample
"""
    df = pd.read_csv(io.StringIO(csv_text))
    mapping = ColumnMapping(
        sample_id="sample_id",
        candidate_id="candidate_id",
        assay_id="assay_id",
        batch_id="batch_id",
        replicate_id="replicate_id",
        raw_measurement="raw_measurement",
        units="units",
        control_role="control_role",
    )

    ingest_res = validate_and_transform_table(
        df,
        mapping,
        known_candidate_ids={"CAN-WT"},
        known_assay_ids={assay.id},
    )
    assert ingest_res.report.accepted_count == 5
    assert ingest_res.report.rejected_count == 0

    # 4. Bulk persist observations
    obs_repo.bulk_add(ingest_res.accepted_observations)
    test_db_session.commit()
    assert obs_repo.count() == 5

    # 5. Checksum verification
    chk1 = obs_repo.compute_dataset_checksum()
    assert isinstance(chk1, str) and len(chk1) == 64

    # 6. Replicate summary calculation
    all_obs = obs_repo.list_all()
    summaries = summarize_all_replicates(all_obs)
    assert len(summaries) == 2  # BLANK and CAN-WT

    wt_sum = next(s for s in summaries if s.sample_id == "CAN-WT")
    assert wt_sum.n_observations == 3
    assert wt_sum.mean > 44.0

    # 7. Prioritization scoring
    profiles = build_candidate_evidence_profiles(cand_repo.list_all(), all_obs, assay_repo.list_all())
    config = PrioritizationConfig(
        criteria=[
            ScoringCriterion(feature_name=f"assay_{assay.id}", weight=1.0, direction=OptimizationDirection.HIGHER_IS_BETTER)
        ]
    )
    ranked = rank_candidates(profiles, config)
    assert len(ranked) == 1
    assert ranked[0].candidate_id == "CAN-WT"
    assert ranked[0].composite_score == 100.0

    # 8. Full audit report generation
    report = generate_full_markdown_report(
        dataset_checksum=chk1,
        candidates=cand_repo.list_all(),
        variants=[],
        assays=assay_repo.list_all(),
        observations=all_obs,
        replicate_summaries=summaries,
        prioritization_scores=ranked,
    )
    assert "EnzyScope" in report.markdown_content
    assert chk1 in report.markdown_content
    assert "Executive Summary" in report.markdown_content
