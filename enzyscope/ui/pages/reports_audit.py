"""
Page 8 — Reports, Provenance & Scientific Audit.
"""

from datetime import datetime, timezone
import io
import streamlit as st
import pandas as pd

from enzyscope.config import settings
from enzyscope.domain.entities import AnalysisRun
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    AnalysisRunRepository,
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
from enzyscope.reporting.exports import (
    export_candidates_to_csv,
    export_prioritization_to_csv,
    export_replicate_summaries_to_csv,
)
from enzyscope.reporting.summaries import generate_full_markdown_report


def render_reports_page():
    st.header("📑 Reports, Data Provenance & Scientific Audit")
    st.caption("Generate complete, 16-section reproducible scientific audit reports traceable to exact inputs, checksums, and software versions.")

    with get_db_session() as session:
        cand_repo = CandidateRepository(session)
        var_repo = VariantRepository(session)
        assay_repo = AssayRepository(session)
        obs_repo = ObservationRepository(session)
        run_repo = AnalysisRunRepository(session)

        cands = cand_repo.list_all()
        variants = var_repo.list_all()
        assays = assay_repo.list_all()
        all_obs = obs_repo.list_all(include_excluded=True)
        recent_runs = run_repo.list_all()
        dataset_checksum = obs_repo.compute_dataset_checksum() if all_obs else "NO_DATA"

    st.subheader("1. Active Dataset Provenance Snapshot")
    st.markdown(f"""
    - **Dataset Cryptographic SHA-256 Checksum:** `{dataset_checksum}`
    - **Total Registered Candidates:** {len(cands)}
    - **Total Engineered Variants:** {len(variants)}
    - **Total Observations:** {len(all_obs)}
    - **EnzyScope Software Version:** v{settings.APP_VERSION}
    """)

    st.markdown("---")
    st.subheader("2. Generate & Download Reproducible Scientific Audit Report")
    st.caption("Includes executive summary, methodology, inclusion criteria, replicate tables, prioritization breakdown, limitations, and follow-up hypotheses.")

    # Calculate default prioritization scores for report
    profiles = build_candidate_evidence_profiles(cands, all_obs, assays)
    default_criteria = [
        ScoringCriterion(feature_name=f"assay_{a.id}", weight=1.0) for a in assays
    ]
    config = PrioritizationConfig(criteria=default_criteria, require_all_features=True)
    scores = rank_candidates(profiles, config)

    from enzyscope.assays.replicate_analysis import summarize_all_replicates
    summaries = summarize_all_replicates(all_obs, group_by_batch=True)

    audit_rep = generate_full_markdown_report(
        dataset_checksum=dataset_checksum,
        candidates=cands,
        variants=variants,
        assays=assays,
        observations=all_obs,
        replicate_summaries=summaries,
        prioritization_scores=scores,
        config_summary={"criteria": [c.feature_name for c in default_criteria]},
    )

    with st.expander("Preview Complete Audit Report (Markdown)", expanded=False):
        st.markdown(audit_rep.markdown_content)

    c_dl1, c_dl2 = st.columns(2)
    with c_dl1:
        st.download_button(
            "⬇️ Download Audit Report (Markdown .md)",
            data=audit_rep.markdown_content.encode("utf-8"),
            file_name=f"EnzyScope_Audit_Report_{datetime.now(timezone.utc).strftime('%Y%m%d')}.md",
            mime="text/markdown",
            type="primary",
        )
    with c_dl2:
        if st.button("💾 Persist this Analysis Run in Database"):
            new_run_id = f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
            run_obj = AnalysisRun(
                id=new_run_id,
                name="Screening Campaign Prioritization Audit",
                software_version=settings.APP_VERSION,
                configuration={"criteria": [c.feature_name for c in default_criteria]},
                dataset_checksum=dataset_checksum,
                included_observation_count=sum(1 for o in all_obs if not o.is_excluded),
                excluded_observation_count=sum(1 for o in all_obs if o.is_excluded),
                results_summary=audit_rep.structured_summary,
            )
            with get_db_session() as session:
                AnalysisRunRepository(session).add(run_obj)
            st.success(f"Persisted analysis run record: `{new_run_id}`")
            st.rerun()

    st.markdown("---")
    st.subheader("3. Data Exports (CSV)")
    e1, e2, e3 = st.columns(3)

    with e1:
        cand_csv_path = settings.EXPORTS_DIR / "candidates_export.csv"
        export_candidates_to_csv(cands, cand_csv_path)
        with open(cand_csv_path, "rb") as f:
            st.download_button("⬇️ Export Candidates (CSV)", f.read(), file_name="candidates.csv", mime="text/csv")

    with e2:
        rep_csv_path = settings.EXPORTS_DIR / "replicates_export.csv"
        export_replicate_summaries_to_csv(summaries, rep_csv_path)
        with open(rep_csv_path, "rb") as f:
            st.download_button("⬇️ Export Replicates (CSV)", f.read(), file_name="replicate_summaries.csv", mime="text/csv")

    with e3:
        prio_csv_path = settings.EXPORTS_DIR / "prioritization_export.csv"
        export_prioritization_to_csv(scores, prio_csv_path)
        with open(prio_csv_path, "rb") as f:
            st.download_button("⬇️ Export Prioritization (CSV)", f.read(), file_name="candidate_prioritization.csv", mime="text/csv")

    st.markdown("---")
    st.subheader("4. Analysis Run Audit Log")
    if recent_runs:
        run_records = [
            {
                "Run ID": r.id,
                "Title": r.name,
                "Software Version": r.software_version,
                "Created At": r.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "Dataset Checksum": f"{r.dataset_checksum[:12]}...",
                "Included Obs": r.included_observation_count,
                "Excluded Obs": r.excluded_observation_count,
            }
            for r in recent_runs
        ]
        st.dataframe(pd.DataFrame(run_records), use_container_width=True, hide_index=True)
    else:
        st.info("No persisted analysis runs yet.")
