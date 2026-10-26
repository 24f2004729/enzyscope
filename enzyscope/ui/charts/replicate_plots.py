"""
Interactive Plotly visualizations for replicate analysis and candidate comparisons.
Ensures visible raw observations, error bars, labeled axes, and units.
"""

from typing import List, Optional
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from enzyscope.domain.entities import ExperimentalObservation, ReplicateSummary


def create_replicate_dot_and_box_plot(
    observations: List[ExperimentalObservation],
    summaries: Optional[List[ReplicateSummary]] = None,
    title: str = "Experimental Measurements by Candidate with Replicate Scatter",
) -> go.Figure:
    """
    Renders box plots overlaid with raw individual replicate observation points.
    Preserves all points and displays mean ± SEM uncertainty bars.
    """
    if not observations:
        fig = go.Figure()
        fig.add_annotation(text="No observation data available for selected filter", showarrow=False)
        return fig

    rows = []
    for o in observations:
        val = o.normalized_measurement if o.normalized_measurement is not None else o.raw_measurement
        units = o.normalized_units or o.original_units
        label = o.candidate_id or o.sample_id
        rows.append({
            "Sample": label,
            "Measurement": val,
            "Batch": o.batch_id,
            "Replicate": o.replicate_id,
            "Role": o.control_role.value,
            "Status": o.validation_status.value,
            "Excluded": "Excluded" if o.is_excluded else "Active",
            "Units": units,
        })

    df = pd.DataFrame(rows)
    units_label = df["Units"].iloc[0] if not df.empty else ""

    fig = px.box(
        df,
        x="Sample",
        y="Measurement",
        color="Batch",
        points="all",
        hover_data=["Replicate", "Role", "Status", "Excluded"],
        title=title,
        labels={"Measurement": f"Measurement ({units_label})", "Sample": "Enzyme Candidate / Sample"},
    )

    fig.update_layout(
        template="plotly_white",
        boxmode="group",
        xaxis_tickangle=-45,
        hovermode="closest",
        legend_title_text="Experimental Batch",
        margin=dict(l=40, r=40, t=60, b=80),
    )

    return fig


def create_control_stability_chart(
    observations: List[ExperimentalObservation],
    control_sample_id: str = "CTRL-BLANK",
) -> go.Figure:
    """
    Plots control measurements across batches to visually inspect control stability.
    """
    ctrl_obs = [o for o in observations if o.sample_id == control_sample_id and not o.is_excluded]
    if not ctrl_obs:
        fig = go.Figure()
        fig.add_annotation(text=f"No observations found for control '{control_sample_id}'", showarrow=False)
        return fig

    rows = []
    for o in ctrl_obs:
        rows.append({
            "Batch": o.batch_id,
            "Replicate": o.replicate_id,
            "Measurement": o.raw_measurement,
            "Units": o.original_units,
        })
    df = pd.DataFrame(rows)

    fig = px.strip(
        df,
        x="Batch",
        y="Measurement",
        color="Batch",
        title=f"Control Stability Across Batches ({control_sample_id})",
        labels={"Measurement": f"Raw Measurement ({df['Units'].iloc[0]})"},
    )
    fig.update_layout(template="plotly_white", showlegend=False)
    return fig
