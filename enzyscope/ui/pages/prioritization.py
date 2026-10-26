"""
Page 7 — Evidence-Based Candidate Prioritization.
"""

import streamlit as st
import pandas as pd

from enzyscope.domain.enums import OptimizationDirection
from enzyscope.persistence.database import get_db_session
from enzyscope.persistence.repositories import (
    AssayRepository,
    CandidateRepository,
    ObservationRepository,
)
from enzyscope.prioritization.evidence import build_candidate_evidence_profiles
from enzyscope.prioritization.explanations import generate_candidate_explanation
from enzyscope.prioritization.scoring import (
    PrioritizationConfig,
    ScoringCriterion,
    rank_candidates,
)
from enzyscope.prioritization.uncertainty import run_weight_sensitivity_analysis
from enzyscope.ui.charts.prioritization_plots import (
    create_evidence_completeness_chart,
    create_prioritization_ranking_chart,
)


def render_prioritization_page():
    st.header("🎯 Evidence-Based Candidate Prioritization")
    st.caption("Configurable, explainable multi-criteria decision ranking with explicit evidence provenance, uncertainty propagation, and sensitivity analysis.")

    with get_db_session() as session:
        cand_repo = CandidateRepository(session)
        assay_repo = AssayRepository(session)
        obs_repo = ObservationRepository(session)

        cands = cand_repo.list_all()
        assays = assay_repo.list_all()
        all_obs = obs_repo.list_all(include_excluded=True)

    if not cands:
        st.info("No candidates registered. Seed demo data or register candidates.")
        return

    # Build evidence profiles
    profiles = build_candidate_evidence_profiles(cands, all_obs, assays)

    # Configuration Sidebar / Expander
    st.subheader("1. Configure Prioritization Criteria & Weights")
    st.caption("Select assays and features to evaluate. Missing features are never imputed as zero; incomplete candidates receive an insufficient-evidence status.")

    available_features = {}
    for a in assays:
        available_features[f"assay_{a.id}"] = f"Assay: {a.name} ({a.measurement_units})"
    available_features["seq_length"] = "Sequence Length (aa)"
    available_features["seq_gravy"] = "Sequence Hydropathy (GRAVY)"

    default_selected = [k for k in available_features if k.startswith("assay_")]
    selected_features = st.multiselect(
        "Select Active Decision Criteria:",
        options=list(available_features.keys()),
        default=default_selected if default_selected else list(available_features.keys())[:1],
        format_func=lambda x: available_features.get(x, x),
    )

    if not selected_features:
        st.warning("Please select at least one criterion.")
        return

    criteria_list = []
    st.markdown("**Criteria Weights & Optimization Direction:**")
    weight_cols = st.columns(len(selected_features))

    for idx, feat in enumerate(selected_features):
        with weight_cols[idx]:
            w = st.slider(f"Weight: {feat.replace('assay_', '')}", min_value=0.1, max_value=2.0, value=1.0, step=0.1)
            direction_choice = st.radio(
                f"Direction ({feat.replace('assay_', '')}):",
                ["Higher is Better", "Lower is Better"],
                index=0,
                key=f"dir_{feat}",
            )
            opt_dir = OptimizationDirection.HIGHER_IS_BETTER if direction_choice == "Higher is Better" else OptimizationDirection.LOWER_IS_BETTER
            criteria_list.append(ScoringCriterion(feature_name=feat, weight=w, direction=opt_dir, is_required=True))

    config = PrioritizationConfig(criteria=criteria_list, require_all_features=True)

    # Rank Candidates
    ranked_scores = rank_candidates(profiles, config)

    # Render Visual Ranking
    st.markdown("---")
    st.subheader("2. Candidate Rankings & Feature Contributions")

    p1, p2 = st.columns([3, 2])
    with p1:
        fig_bar = create_prioritization_ranking_chart(ranked_scores)
        st.plotly_chart(fig_bar, use_container_width=True)
    with p2:
        fig_donut = create_evidence_completeness_chart(ranked_scores)
        st.plotly_chart(fig_donut, use_container_width=True)

    # Ranking Table
    st.markdown("---")
    st.subheader("3. Prioritization Leaderboard & Evidence Completeness")
    table_rows = []
    for sc in ranked_scores:
        table_rows.append({
            "Rank": f"#{sc.rank}" if sc.rank else "—",
            "Candidate ID": sc.candidate_id,
            "Candidate Name": sc.candidate_name,
            "Composite Score": f"{sc.composite_score:.1f}/100" if sc.composite_score is not None else "N/A",
            "Recommendation Category": sc.recommendation.value,
            "Replicate SEM": f"±{sc.uncertainty_score:.1f}" if sc.composite_score is not None else "N/A",
            "Missing Assays": ", ".join(sc.missing_features) if sc.missing_features else "None (Complete)",
            "Status": "Eligible" if sc.is_eligible else "Excluded",
        })
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    # Explainability & Deep Dive
    st.markdown("---")
    st.subheader("4. Explainability & Transparent Candidate Audit")
    cand_select = st.selectbox("Inspect Candidate Decision Explanation:", [s.candidate_id for s in ranked_scores], format_func=lambda cid: f"{cid} - {next(s.candidate_name for s in ranked_scores if s.candidate_id == cid)}")
    target_score = next(s for s in ranked_scores if s.candidate_id == cand_select)

    explanation_md = generate_candidate_explanation(target_score)
    st.markdown(explanation_md)

    # Sensitivity Analysis
    st.markdown("---")
    st.subheader("5. Weight Sensitivity Analysis (Robustness Check)")
    st.caption("Perturbs criterion weights by ±20% to check whether ranking order is fragile or robust to human weighting choices.")

    sens_report = run_weight_sensitivity_analysis(profiles, config, perturbation_pct=0.20)
    s_c1, s_c2, s_c3 = st.columns(3)
    s_c1.metric("Mean Spearman Rank Correlation (ρ)", f"{sens_report.mean_rank_correlation:.2f}")
    s_c2.metric("Max Rank Displacement", f"{sens_report.max_rank_displacement} spots")
    s_c3.metric("Robustness Status", "Sensitive" if sens_report.is_sensitive else "Robust", delta="Check Assumptions" if sens_report.is_sensitive else "Stable", delta_color="inverse" if sens_report.is_sensitive else "normal")

    if sens_report.is_sensitive:
        st.warning(f"⚠️ {sens_report.interpretation}")
    else:
        st.success(f"✓ {sens_report.interpretation}")
