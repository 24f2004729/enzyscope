"""
Interactive visualizations for candidate prioritization and feature attribution.
"""

from typing import List
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from enzyscope.domain.entities import PrioritizationCandidateScore


def create_prioritization_ranking_chart(
    scores: List[PrioritizationCandidateScore],
) -> go.Figure:
    """
    Renders stacked bar chart displaying the exact score contribution from each feature.
    Includes replicate uncertainty error bars.
    """
    ranked = [s for s in scores if s.composite_score is not None and s.rank is not None]
    if not ranked:
        fig = go.Figure()
        fig.add_annotation(text="No candidates eligible for ranking under current criteria.", showarrow=False)
        return fig

    # Build stacked records
    rows = []
    for s in ranked:
        for feat, contrib in s.feature_contributions.items():
            rows.append({
                "Candidate": f"#{s.rank} {s.candidate_name}",
                "Feature": feat,
                "Contribution": contrib,
                "Recommendation": s.recommendation.value,
                "Uncertainty": s.uncertainty_score,
            })

    df = pd.DataFrame(rows)
    fig = px.bar(
        df,
        x="Candidate",
        y="Contribution",
        color="Feature",
        title="Candidate Prioritization Ranking: Feature Contribution Breakdown",
        labels={"Contribution": "Score Points (0 - 100)", "Candidate": "Candidate Rank & Name"},
    )

    fig.update_layout(
        template="plotly_white",
        barmode="stack",
        xaxis_tickangle=-30,
        margin=dict(l=40, r=40, t=60, b=80),
    )

    return fig


def create_evidence_completeness_chart(
    scores: List[PrioritizationCandidateScore],
) -> go.Figure:
    """
    Donut chart of candidate recommendation categories.
    """
    categories = [s.recommendation.value for s in scores]
    if not categories:
        fig = go.Figure()
        return fig

    series = pd.Series(categories).value_counts().reset_index()
    series.columns = ["Category", "Count"]

    fig = px.pie(
        series,
        names="Category",
        values="Count",
        hole=0.45,
        title="Candidate Recommendation Category Distribution",
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=50, b=20))
    return fig
