"""
Visualizations for protein sequence descriptors and amino acid composition.
"""

from typing import Dict
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from enzyscope.sequences.descriptors import KYTE_DOOLITTLE


def create_amino_acid_composition_chart(
    frequencies: Dict[str, float],
    sequence_label: str = "Enzyme Sequence",
) -> go.Figure:
    """
    Bar chart showing amino acid residue frequencies colored by physicochemical property.
    """
    if not frequencies:
        fig = go.Figure()
        return fig

    # Group residues by property
    def get_property(aa: str) -> str:
        if aa in "KRH":
            return "Basic (+)"
        elif aa in "DE":
            return "Acidic (-)"
        elif aa in "AVILMFYW":
            return "Hydrophobic"
        elif aa in "STNQ":
            return "Polar Neutral"
        elif aa in "PG":
            return "Special / Flexible"
        elif aa == "C":
            return "Cysteine"
        return "Other"

    rows = []
    for aa, freq in sorted(frequencies.items()):
        rows.append({
            "Residue": aa,
            "Frequency": freq * 100.0,
            "Property": get_property(aa),
        })

    df = pd.DataFrame(rows)
    fig = px.bar(
        df,
        x="Residue",
        y="Frequency",
        color="Property",
        title=f"Amino Acid Composition (%): {sequence_label}",
        labels={"Frequency": "Relative Frequency (%)"},
        color_discrete_map={
            "Basic (+)": "#2b5c8f",
            "Acidic (-)": "#d95f02",
            "Hydrophobic": "#7570b3",
            "Polar Neutral": "#1b9e77",
            "Special / Flexible": "#e7298a",
            "Cysteine": "#e6ab02",
            "Other": "#666666",
        },
    )
    fig.update_layout(template="plotly_white", margin=dict(l=40, r=40, t=50, b=40))
    return fig


def create_hydropathy_profile_chart(
    sequence: str,
    window_size: int = 9,
    label: str = "Enzyme",
) -> go.Figure:
    """
    Generates Kyte-Doolittle hydropathy profile across a sliding window.
    """
    clean = "".join(sequence.split()).upper()
    if len(clean) < window_size:
        fig = go.Figure()
        fig.add_annotation(text="Sequence shorter than window size", showarrow=False)
        return fig

    values = [KYTE_DOOLITTLE.get(aa, 0.0) for aa in clean]
    window_means = []
    positions = []

    half = window_size // 2
    for i in range(half, len(values) - half):
        win = values[i - half : i + half + 1]
        window_means.append(sum(win) / len(win))
        positions.append(i + 1)  # 1-based biological coordinate

    df = pd.DataFrame({
        "Residue Position": positions,
        "Hydropathy": window_means,
    })

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["Residue Position"],
        y=df["Hydropathy"],
        mode="lines",
        line=dict(color="#1f77b4", width=2),
        name="Hydropathy (KD)",
    ))

    # Add zero reference line
    fig.add_hline(y=0.0, line_dash="dash", line_color="gray", annotation_text="Hydrophobic / Hydrophilic boundary")

    fig.update_layout(
        title=f"Kyte-Doolittle Hydropathy Profile (Window = {window_size} aa): {label}",
        xaxis_title="Residue Position (1-based)",
        yaxis_title="Average Hydropathy Index",
        template="plotly_white",
        margin=dict(l=40, r=40, t=50, b=40),
    )

    return fig
