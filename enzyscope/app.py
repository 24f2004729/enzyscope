"""
EnzyScope — Master Research Application Entrypoint.
Streamlit application for enzyme screening, variant comparison, and candidate prioritization.
"""

import streamlit as st

from enzyscope.config import settings
from enzyscope.persistence.database import init_db
from enzyscope.ui.pages.assay_explorer import render_assay_explorer_page
from enzyscope.ui.pages.candidate_registry import render_candidate_registry_page
from enzyscope.ui.pages.data_import import render_data_import_page
from enzyscope.ui.pages.overview import render_overview_page
from enzyscope.ui.pages.prioritization import render_prioritization_page
from enzyscope.ui.pages.reports_audit import render_reports_page
from enzyscope.ui.pages.sequence_lab import render_sequence_lab_page
from enzyscope.ui.pages.structure_explorer import render_structure_explorer_page


def main():
    st.set_page_config(
        page_title="EnzyScope — Enzyme Screening & Prioritization",
        page_icon="🔬",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Ensure database schema is initialized
    init_db()

    # Sidebar Navigation
    st.sidebar.title("🔬 EnzyScope")
    st.sidebar.caption(f"v{settings.APP_VERSION} | Scientific Enzyme Screening")

    pages = {
        "Overview & Metrics": render_overview_page,
        "Candidate Registry": render_candidate_registry_page,
        "Data Import & Validation": render_data_import_page,
        "Assay Explorer & QC": render_assay_explorer_page,
        "Sequence Lab & Mutation": render_sequence_lab_page,
        "Structure Explorer": render_structure_explorer_page,
        "Candidate Prioritization": render_prioritization_page,
        "Reports & Audit Log": render_reports_page,
    }

    selection = st.sidebar.radio(
        "Navigation:",
        list(pages.keys()),
        index=0,
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    **Core Principles:**
    - Real calculations only
    - No zero-imputation
    - Replicate SEM propagation
    - Full provenance tracking
    """)

    # Render selected page
    page_func = pages[selection]
    page_func()


if __name__ == "__main__":
    main()
