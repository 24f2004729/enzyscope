"""
Page 3 — Experimental Data Ingestion & Validation.
"""

import streamlit as st
import pandas as pd

from enzyscope.domain.exceptions import SecurityValidationError
from enzyscope.ingestion.column_mapping import ColumnMapping, infer_column_mapping
from enzyscope.ingestion.readers import read_tabular_preview, parse_full_table
from enzyscope.ingestion.validation import validate_and_transform_table
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
)
from enzyscope.security.file_safety import sanitize_filename, validate_file_size


def render_data_import_page():
    st.header("📥 Experimental Data Import & Ingestion")
    st.caption("Upload raw screening CSV datasets, configure flexible column mappings, inspect row-level validation reports, and persist measurements.")

    uploaded_file = st.file_uploader(
        "Upload Screening CSV / TSV file:",
        type=["csv", "tsv", "txt"],
        help="Upload tabular experimental screening results. Max 15 MB.",
    )

    if uploaded_file is None:
        st.info("💡 Upload a CSV file above, or use the pre-packaged example at `data/examples/screening_data_example.csv`.")
        return

    # Check file size & sanitize filename
    try:
        raw_bytes = uploaded_file.getvalue()
        validate_file_size(raw_bytes)
        safe_name = sanitize_filename(uploaded_file.name)
    except SecurityValidationError as e:
        st.error(f"Security validation blocked upload: {str(e)}")
        return

    # Read preview
    try:
        preview_df, total_rows, columns = read_tabular_preview(raw_bytes)
    except Exception as e:
        st.error(f"Failed to read tabular file: {str(e)}")
        return

    st.subheader(f"Data Preview: {safe_name} ({total_rows} total rows)")
    st.dataframe(preview_df.head(8), use_container_width=True)

    # Column Mapping
    st.markdown("---")
    st.subheader("1. Harmonize Column Schema")
    st.caption("Map source columns to recognized EnzyScope fields. Auto-inferred matches are pre-selected.")

    inferred = infer_column_mapping(columns)
    col_options = ["(None / Omit)"] + columns

    def get_index(canonical: str, default: int = 0) -> int:
        match = inferred.get(canonical)
        if match and match in columns:
            return columns.index(match) + 1
        return default

    with st.expander("Configure Column Mappings", expanded=True):
        m1, m2 = st.columns(2)
        with m1:
            map_sample = st.selectbox("Sample ID Column (Required):", col_options, index=get_index("sample_id", 1))
            map_meas = st.selectbox("Measurement Column (Required):", col_options, index=get_index("raw_measurement", 2))
            map_cand = st.selectbox("Candidate ID Column (Optional):", col_options, index=get_index("candidate_id", 0))
            map_var = st.selectbox("Variant ID Column (Optional):", col_options, index=get_index("variant_id", 0))
            map_assay = st.selectbox("Assay ID Column (Optional if default specified):", col_options, index=get_index("assay_id", 0))

        with m2:
            map_batch = st.selectbox("Batch Column (Optional):", col_options, index=get_index("batch_id", 0))
            map_rep = st.selectbox("Replicate ID Column (Optional):", col_options, index=get_index("replicate_id", 0))
            map_units = st.selectbox("Units Column (Optional if default specified):", col_options, index=get_index("units", 0))
            map_role = st.selectbox("Control Role Column (Optional):", col_options, index=get_index("control_role", 0))

        # Defaults if column omitted
        st.markdown("**Fallback Defaults (Used when columns are not present in CSV):**")
        d1, d2, d3 = st.columns(3)
        with d1:
            with get_db_session() as session:
                existing_assays = [a.id for a in AssayRepository(session).list_all()]
            default_assay = st.selectbox("Default Assay Protocol:", existing_assays if existing_assays else ["ASSAY-ESTERASE-01"])
        with d2:
            default_units = st.text_input("Default Units:", value="umol/min/mg")
        with d3:
            default_batch = st.text_input("Default Batch ID:", value="BATCH-2026-01")

    # Validation execution
    st.markdown("---")
    st.subheader("2. Validate Experimental Data")

    if map_sample == "(None / Omit)" or map_meas == "(None / Omit)":
        st.warning("Sample ID and Raw Measurement columns must be mapped to proceed.")
        return

    mapping = ColumnMapping(
        sample_id=map_sample,
        raw_measurement=map_meas,
        candidate_id=map_cand if map_cand != "(None / Omit)" else None,
        variant_id=map_var if map_var != "(None / Omit)" else None,
        assay_id=map_assay if map_assay != "(None / Omit)" else None,
        default_assay_id=default_assay,
        batch_id=map_batch if map_batch != "(None / Omit)" else None,
        default_batch_id=default_batch,
        replicate_id=map_rep if map_rep != "(None / Omit)" else None,
        units=map_units if map_units != "(None / Omit)" else None,
        default_units=default_units,
        control_role=map_role if map_role != "(None / Omit)" else None,
    )

    full_df = parse_full_table(raw_bytes)
    with get_db_session() as session:
        known_cand_ids = {c.id for c in CandidateRepository(session).list_all()}
        known_assay_ids = {a.id for a in AssayRepository(session).list_all()}

    ingestion_res = validate_and_transform_table(
        full_df,
        mapping,
        source_filename=safe_name,
        known_candidate_ids=known_cand_ids,
        known_assay_ids=known_assay_ids,
    )

    rep = ingestion_res.report
    v1, v2, v3, v4 = st.columns(4)
    v1.metric("Total Rows", rep.total_rows_inspected)
    v2.metric("Accepted (Valid)", rep.accepted_count)
    v3.metric("Flagged for Review", rep.flagged_count)
    v4.metric("Rejected (Errors)", rep.rejected_count, delta=f"{rep.rejected_count} rejected" if rep.rejected_count > 0 else None, delta_color="inverse")

    # Issue breakdown
    if rep.issues:
        st.subheader("Validation Issues & Triage")
        issue_rows = [
            {
                "Row #": i.row_index,
                "Sample": i.sample_id or "N/A",
                "Column": i.column_name or "General",
                "Severity": i.severity,
                "Issue Type": i.issue_type,
                "Explanation": i.message,
            }
            for i in rep.issues
        ]
        st.dataframe(pd.DataFrame(issue_rows), use_container_width=True, hide_index=True)

        # Download validation report
        val_df = pd.DataFrame(issue_rows)
        csv_report = val_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download Validation Report (CSV)",
            data=csv_report,
            file_name=f"validation_report_{safe_name}.csv",
            mime="text/csv",
        )

    # Confirmation
    st.markdown("---")
    st.subheader("3. Confirm & Ingest")
    to_persist = ingestion_res.accepted_observations + ingestion_res.flagged_observations

    if not to_persist:
        st.error("No valid observations to ingest. Please review rejected rows.")
        return

    st.write(f"Ready to ingest **{len(to_persist)}** observations ({len(ingestion_res.accepted_observations)} accepted, {len(ingestion_res.flagged_observations)} flagged).")

    if st.button("Confirm and Commit Observations to Database", type="primary"):
        with get_db_session() as session:
            obs_repo = ObservationRepository(session)
            added_count = obs_repo.bulk_add(to_persist)
        st.success(f"Successfully committed {added_count} observations to database!")
        st.rerun()
