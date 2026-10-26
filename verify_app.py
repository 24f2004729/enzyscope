"""
Verification script testing database initialization, demo data seeding,
replicate summaries, prioritization, and report export without starting Streamlit server.
"""

from enzyscope.domain.demo_data import seed_database_with_demo_data
from enzyscope.persistence.database import get_db_session, init_db
from enzyscope.persistence.repositories import (
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
    VariantRepository,
)
from enzyscope.prioritization.evidence import build_candidate_evidence_profiles
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)
from enzyscope.prioritization.uncertainty import run_weight_sensitivity_analysis
from enzyscope.reporting.summaries import generate_full_markdown_report
from enzyscope.sequences.alignment import perform_pairwise_alignment
from enzyscope.sequences.descriptors import calculate_sequence_descriptors
from enzyscope.sequences.mutation_analysis import detect_mutations
from enzyscope.structures.parsers import parse_pdb_content


def run_verification():
    print("1. Initializing database schema...")
    init_db()

    print("2. Seeding database with demonstration dataset...")
    with get_db_session() as session:
        nc, nv, na, no = seed_database_with_demo_data(session)
    print(f"   Seeded: {nc} candidates, {nv} variants, {na} assays, {no} observations.")

    print("3. Querying persisted data...")
    with get_db_session() as session:
        cands = CandidateRepository(session).list_all()
        variants = VariantRepository(session).list_all()
        assays = AssayRepository(session).list_all()
        obs = ObservationRepository(session).list_all()
        chk = ObservationRepository(session).compute_dataset_checksum()

    assert len(cands) == 4, f"Expected 4 candidates, got {len(cands)}"
    assert len(variants) == 3, f"Expected 3 variants, got {len(variants)}"
    assert len(obs) > 0, "Expected observations to be populated"
    print(f"   Dataset Checksum: {chk}")

    print("4. Testing sequence descriptors & alignment...")
    calb = next(c for c in cands if "CALB" in c.id)
    desc = calculate_sequence_descriptors(calb.sequence)
    print(f"   CalB length: {desc.length} aa, MW: {desc.molecular_weight_da:.1f} Da, pI: {desc.theoretical_pi:.2f}")

    aln = perform_pairwise_alignment(cands[0].sequence, cands[1].sequence)
    print(f"   Pairwise alignment score ({cands[0].id} vs {cands[1].id}): {aln.score:.1f}")

    print("5. Testing mutation analysis...")
    var1 = next(v for v in variants if "01" in v.id)
    mut_res = detect_mutations(calb.sequence, var1.variant_sequence, declared_mutation_label=var1.variant_label)
    assert mut_res.total_mutations == 1
    print(f"   Identified mutation: {mut_res.substitutions[0].label_hgvs}")

    print("6. Testing candidate prioritization & sensitivity analysis...")
    profiles = build_candidate_evidence_profiles(cands, obs, assays)
    criteria = [
        ScoringCriterion(feature_name=f"assay_{a.id}", weight=1.0) for a in assays
    ]
    config = PrioritizationConfig(criteria=criteria, require_all_features=True)
    ranked = rank_candidates(profiles, config)
    for r in ranked:
        print(f"   Rank #{r.rank}: {r.candidate_name} ({r.candidate_id}) - Score: {r.composite_score} - {r.recommendation.value}")

    sens = run_weight_sensitivity_analysis(profiles, config)
    print(f"   Sensitivity Status: {'Sensitive' if sens.is_sensitive else 'Robust'} (rho={sens.mean_rank_correlation:.2f})")

    print("7. Generating full 16-section reproducible scientific audit report...")
    from enzyscope.assays.replicate_analysis import summarize_all_replicates
    summaries = summarize_all_replicates(obs)
    report = generate_full_markdown_report(
        dataset_checksum=chk,
        candidates=cands,
        variants=variants,
        assays=assays,
        observations=obs,
        replicate_summaries=summaries,
        prioritization_scores=ranked,
    )
    assert len(report.markdown_content) > 1000
    print(f"   Audit report generated successfully ({len(report.markdown_content)} characters).")

    print("\n>>> ALL VERIFICATION CHECKS PASSED PERFECTLY! <<<")


if __name__ == "__main__":
    run_verification()
