"""
Page 4 — Assay Explorer, Quality Control & Statistical Comparisons.
"""

import streamlit as st
import pandas as pd

from enzyscope.assays.definitions import get_standard_assay_catalog
from enzyscope.assays.normalization import normalize_observations
from enzyscope.assays.quality_control import (
    detect_outliers_iqr,
    detect_outliers_modified_zscore,
    validate_batch_controls,
)
from enzyscope.assays.replicate_analysis import summarize_all_replicates
from enzyscope.domain.enums import NormalizationMethod
from enzyscope.domain.exceptions import IncomparableAssaysError, IncompatibleUnitsError
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
)
from enzyscope.statistics.comparisons import compare_candidates
from enzyscope.ui.charts.replicate_plots import (
    create_control_stability_chart,
    create_replicate_dot_and_box_plot,
)


def render_assay_explorer_page():
    st.header("📊 Assay Explorer & Quality Control")
    st.caption("Inspect replicate variation, control behavior, execute normalization, detect outliers, and perform statistical candidate comparisons.")

    with get_db_session() as session:
        assay_repo = AssayRepository(session)
        obs_repo = ObservationRepository(session)
        cand_repo = CandidateRepository(session)

        assays = assay_repo.list_all()
        if not assays:
            st.info("No assays registered. Seed demo data or import experiments.")
            return

        all_obs = obs_repo.list_all(include_excluded=True)

    if not all_obs:
        st.info("No observations found in database. Ingest screening data to explore assays.")
        return

    # Filters
    f1, f2, f3 = st.columns(3)
    with f1:
        assay_options = {a.id: f"{a.name} ({a.id})" for a in assays}
        selected_assay_id = st.selectbox("Select Assay Protocol:", list(assay_options.keys()), format_func=lambda x: assay_options[x])
        selected_assay = next(a for a in assays if a.id == selected_assay_id)

    with f2:
        assay_obs = [o for o in all_obs if o.assay_id == selected_assay_id]
        batches = sorted(list({o.batch_id for o in assay_obs}))
        selected_batch = st.selectbox("Filter Experimental Batch:", ["(All Batches)"] + batches)

    with f3:
        norm_method_str = st.selectbox(
            "Display Normalization Method:",
            [m.value for m in NormalizationMethod],
            index=0,
            help="Apply on-the-fly traceable normalization.",
        )
        selected_norm = NormalizationMethod(norm_method_str)

    # Filter by batch
    filtered_obs = assay_obs
    if selected_batch != "(All Batches)":
        filtered_obs = [o for o in filtered_obs if o.batch_id == selected_batch]

    # Normalize observations if requested
    normed_obs, norm_records = normalize_observations(filtered_obs, selected_norm)

    # Tabs for Analysis
    tab_dist, tab_reps, tab_qc, tab_compare = st.tabs([
        "📈 Replicate Distributions",
        "📋 Replicate Summaries",
        "🛡️ Quality Control & Outliers",
        "⚖️ Candidate Comparison",
    ])

    with tab_dist:
        st.subheader(f"Measurement Distributions: {selected_assay.name}")
        fig = create_replicate_dot_and_box_plot(
            normed_obs,
            title=f"{selected_assay.name} ({normed_obs[0].normalized_units if normed_obs else selected_assay.measurement_units})",
        )
        st.plotly_chart(fig, use_container_width=True)

        # Observation table with exclusion toggles
        st.markdown("---")
        st.subheader("Observations Table & Exclusion Management")
        obs_rows = []
        for o in normed_obs:
            obs_rows.append({
                "Obs ID": o.id,
                "Sample": o.sample_id,
                "Candidate": o.candidate_id or "—",
                "Batch": o.batch_id,
                "Rep": o.replicate_id,
                "Raw Measurement": o.raw_measurement,
                "Normalized": round(o.normalized_measurement, 4) if o.normalized_measurement is not None else "—",
                "Units": o.normalized_units or o.original_units,
                "Role": o.control_role.value,
                "Status": o.validation_status.value,
                "Flags": "; ".join(o.validation_flags) if o.validation_flags else "None",
                "Excluded": o.is_excluded,
            })
        st.dataframe(pd.DataFrame(obs_rows), use_container_width=True, hide_index=True)

    with tab_reps:
        st.subheader("Sample Replicate Statistics")
        summaries = summarize_all_replicates(normed_obs, group_by_batch=(selected_batch != "(All Batches)"))

        if not summaries:
            st.info("No replicate summaries available.")
        else:
            sum_rows = []
            for s in summaries:
                cv_disp = f"{s.cv * 100.0:.1f}%" if s.cv is not None and s.cv_is_reliable else ("Unreliable (mean ~ 0)" if not s.cv_is_reliable else "N/A")
                ci_disp = f"[{s.ci_95_lower:.2f}, {s.ci_95_upper:.2f}]" if s.ci_95_lower is not None else "N/A"
                sum_rows.append({
                    "Sample ID": s.sample_id,
                    "Candidate": s.candidate_id or "—",
                    "Batch": s.batch_id,
                    "Replicates (n)": s.n_observations,
                    "Mean": round(s.mean, 4),
                    "Median": round(s.median, 4),
                    "Std Dev": round(s.std_dev, 4),
                    "SEM": round(s.std_error, 4),
                    "95% CI": ci_disp,
                    "CV": cv_disp,
                    "Units": s.units,
                })
            st.dataframe(pd.DataFrame(sum_rows), use_container_width=True, hide_index=True)

    with tab_qc:
        st.subheader("Assay Quality Control & Outlier Diagnostics")
        c_qc1, c_qc2 = st.columns(2)

        # Batch control reports
        with c_qc1:
            st.markdown("#### Control Validation per Batch")
            ctrl_reports = validate_batch_controls(assay_obs, selected_assay)
            for b_id, rep in ctrl_reports.items():
                if rep.is_valid:
                    st.success(f"**Batch `{b_id}`: Controls PASSED**")
                else:
                    st.error(f"**Batch `{b_id}`: Control ISSUES DETECTED**")
                for chk in rep.passed_checks:
                    st.caption(f"✓ {chk}")
                for iss in rep.issues:
                    st.warning(f"⚠️ {iss}")

        # Outlier diagnostics
        with c_qc2:
            st.markdown("#### Diagnostic Outlier Detection")
            iqr_outliers = detect_outliers_iqr(assay_obs)
            modz_outliers = detect_outliers_modified_zscore(assay_obs)
            all_diag = iqr_outliers + modz_outliers

            if not all_diag:
                st.info("No statistical outliers detected across replicate groups.")
            else:
                for diag in all_diag:
                    st.warning(
                        f"**Observation `{diag.observation_id}` ({diag.sample_id}, {diag.batch_id}):**  \n"
                        f"- Method: `{diag.method_used}`  \n"
                        f"- Measurement: {diag.raw_measurement}  \n"
                        f"- Shift if excluded: **{diag.percent_shift_if_excluded:+.1f}%** (with: {diag.mean_with_outlier:.2f}, without: {diag.mean_without_outlier:.2f})  \n"
                        f"- Reason: {diag.reason}"
                    )

    with tab_compare:
        st.subheader("Rigorous Pairwise Candidate Comparison")
        st.caption("Performs Welch's t-test, Mann-Whitney U, Cohen's d, and Cliff's delta with pre-comparison comparability validation.")

        cands = cand_repo.list_all()
        cand_ids = [c.id for c in cands]
        if len(cand_ids) < 2:
            st.info("At least two candidates are required for pairwise comparison.")
            return

        cp1, cp2 = st.columns(2)
        with cp1:
            cand_a_id = st.selectbox("Candidate A (Reference / Comparison):", cand_ids, index=0)
        with cp2:
            cand_b_id = st.selectbox("Candidate B (Test Candidate):", cand_ids, index=min(1, len(cand_ids) - 1))

        if cand_a_id == cand_b_id:
            st.warning("Select two different candidates to compare.")
            return

        obs_a = [o for o in normed_obs if o.candidate_id == cand_a_id and not o.is_excluded]
        obs_b = [o for o in normed_obs if o.candidate_id == cand_b_id and not o.is_excluded]

        if not obs_a or not obs_b:
            st.warning(f"One or both candidates have no observations under assay `{selected_assay.id}`.")
            return

        try:
            name_a = next(c.name for c in cands if c.id == cand_a_id)
            name_b = next(c.name for c in cands if c.id == cand_b_id)
            cmp_res = compare_candidates(obs_a, obs_b, name_a=name_a, name_b=name_b)

            m_c1, m_c2, m_c3, m_c4 = st.columns(4)
            m_c1.metric(f"Mean ({cand_a_id})", f"{cmp_res.mean_a:.3f}")
            m_c2.metric(f"Mean ({cand_b_id})", f"{cmp_res.mean_b:.3f}")
            m_c3.metric("Difference (A - B)", f"{cmp_res.mean_diff:+.3f}")
            m_c4.metric(
                "Welch's p-value",
                f"{cmp_res.welch_p_val:.4g}" if cmp_res.welch_p_val is not None else "N/A",
                delta="Significant (p < 0.05)" if cmp_res.is_statistically_significant else "Not Significant",
                delta_color="normal" if cmp_res.is_statistically_significant else "off",
            )

            st.markdown(f"""
            - **Cohen's d (Effect Size):** `{cmp_res.cohens_d:.2f if cmp_res.cohens_d is not None else 'N/A'}` ({cmp_res.practical_significance})
            - **Cliff's delta (Nonparametric):** `{cmp_res.cliffs_delta:.2f if cmp_res.cliffs_delta is not None else 'N/A'}`
            - **Mann-Whitney U:** `{cmp_res.mann_whitney_u}` (p = {cmp_res.mann_whitney_p:.4g if cmp_res.mann_whitney_p is not None else 'N/A'})
            """)

            if cmp_res.warnings:
                for w in cmp_res.warnings:
                    st.warning(f"⚠️ Comparability Caveat: {w}")

        except (IncomparableAssaysError, IncompatibleUnitsError) as e:
            st.error(f"Scientific Comparison Blocked: {str(e)}")
