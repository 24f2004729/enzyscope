"""
Page 1 — Overview & Research Dashboard Metrics.
"""

import streamlit as st
import pandas as pd

from enzyscope.config import settings
from enzyscope.domain.demo_data import seed_database_with_demo_data
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    AnalysisRunRepository,
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
    VariantRepository,
)


def render_overview_page():
    st.header("🔬 EnzyScope — Research Overview & Status")
    st.caption("A rigorous computational platform for enzyme screening data management, variant comparison, and candidate prioritization.")

    with get_db_session() as session:
        cand_repo = CandidateRepository(session)
        var_repo = VariantRepository(session)
        assay_repo = AssayRepository(session)
        obs_repo = ObservationRepository(session)
        run_repo = AnalysisRunRepository(session)

        n_cand = cand_repo.count()
        n_var = var_repo.count()
        n_assays = assay_repo.count()
        n_obs = obs_repo.count()
        n_review = obs_repo.count_review_needed()
        recent_runs = run_repo.list_all()[:5]
        dataset_checksum = obs_repo.compute_dataset_checksum() if n_obs > 0 else "N/A (No observations)"

    # Metric Cards
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Enzyme Candidates", n_cand)
    col2.metric("Variants", n_var)
    col3.metric("Assay Protocols", n_assays)
    col4.metric("Observations", n_obs)
    col5.metric("Review Required", n_review, delta=f"{n_review} flagged" if n_review > 0 else None, delta_color="inverse")

    st.markdown("---")

    # If database is completely empty, offer one-click demo data seeding
    if n_cand == 0:
        st.info("💡 Workspace database is currently empty. You can load authentic demonstration data (Lipases & Esterases) or import your own data in the Data Import tab.")
        if st.button("🚀 Load Synthetic Demonstration Dataset (CalB, EstA, PFL)", type="primary"):
            with get_db_session() as session:
                nc, nv, na, no = seed_database_with_demo_data(session)
            st.success(f"Successfully loaded {nc} candidates, {nv} variants, {na} assays, and {no} observations!")
            st.rerun()

    # System Status & Scientific Integrity Checklist
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("Dataset Provenance & Integrity")
        st.markdown(f"""
        - **Local Database Path:** `{settings.DB_PATH.as_posix()}`
        - **Current Dataset Checksum:** `{dataset_checksum}`
        - **Engine & Storage Mode:** SQLite (WAL mode, Foreign Keys Active)
        - **Software Version:** `{settings.APP_VERSION}`
        """)

        st.subheader("Registered Assay Protocols")
        with get_db_session() as session:
            assays = AssayRepository(session).list_all()
        if assays:
            assay_data = [
                {
                    "Assay ID": a.id,
                    "Name": a.name,
                    "Type": a.measurement_type.value,
                    "Units": a.measurement_units,
                    "Direction": a.desirable_direction.value,
                    "Default Normalization": a.default_normalization.value,
                }
                for a in assays
            ]
            st.dataframe(pd.DataFrame(assay_data), use_container_width=True, hide_index=True)
        else:
            st.write("No assay protocols registered.")

    with c2:
        st.subheader("Scientific Verification Rules")
        st.markdown("""
        > **1. Scientific Honesty:** Never impute zero for missing biological observations.  
        > **2. Replicate Semantics:** Distinguish technical repeats from independent biological samples.  
        > **3. Comparability:** Never rank candidates across incompatible assay protocols.  
        > **4. Explainability:** Every priority score decomposes into exact feature contributions.  
        > **5. Security:** Untrusted CSVs and FASTA sequences are strictly sanitized.
        """)

        st.subheader("Recent Analysis Runs")
        if recent_runs:
            run_data = [
                {
                    "Run ID": r.id,
                    "Title": r.name,
                    "Created": r.created_at.strftime("%Y-%m-%d %H:%M"),
                    "Observations": r.included_observation_count,
                }
                for r in recent_runs
            ]
            st.dataframe(pd.DataFrame(run_data), use_container_width=True, hide_index=True)
        else:
            st.caption("No analysis runs recorded yet. Execute comparisons or candidate prioritization to create an auditable run.")
