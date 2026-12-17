import plotly.graph_objects as go

PALETTE = {
    "navy": "#0F172A",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "green": "#10B981",
    "amber": "#D97706",
    "red": "#DC2626",
    "slate": "#64748B",
    "grid": "#E2E8F0",
}


def style_figure(
    fig: go.Figure,
    title: str = "",
    height: int = 360,
    xaxis_title: str = "",
    yaxis_title: str = "",
) -> go.Figure:
    """Apply clean, consistent executive styling to any Plotly chart."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=PALETTE["navy"]), x=0.0),
        height=height,
        margin=dict(l=16, r=16, t=48 if title else 24, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(color=PALETTE["navy"], size=12),
        xaxis=dict(title=xaxis_title, showgrid=False, linecolor=PALETTE["grid"]),
        yaxis=dict(title=yaxis_title, gridcolor=PALETTE["grid"], zerolinecolor=PALETTE["grid"]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    return fig
