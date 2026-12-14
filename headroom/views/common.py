"""Shared figure styling: range-frame axes, two ticks, no gridlines, no card backgrounds.

AI-assisted (Claude) for Group 61.
"""

import plotly.graph_objects as go

from .. import config

FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def base_layout(**kw) -> dict:
    layout = dict(
        font=dict(family=FONT, size=12, color=config.INK),
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=50, r=10, t=10, b=45),
        showlegend=False,
        hoverlabel=dict(font=dict(family=FONT, size=12), bgcolor="white"),
        uirevision="keep",   # keep zoom and brushes when a figure is redrawn
    )
    layout.update(kw)
    return layout


def range_axis(lo, hi, title="", log=False, fmt=None, pad=0.04) -> dict:
    """An axis that only labels its data range (Tufte's range frame)."""
    import math

    if log:
        a, b = math.log10(lo), math.log10(hi)
        span = b - a
        rng = [a - pad * span, b + pad * span]
    else:
        span = hi - lo
        rng = [lo - pad * span, hi + pad * span]
    text = [fmt(lo), fmt(hi)] if fmt else None
    return dict(
        type="log" if log else "linear",
        range=rng,
        tickvals=[lo, hi],
        ticktext=text,
        showgrid=False,
        zeroline=False,
        showline=True,
        linecolor="#555",
        linewidth=1,
        ticks="",
        title=dict(text=title, font=dict(size=12, color="#444"), standoff=4),
        tickfont=dict(size=12, color="#444"),
        fixedrange=False,
    )


def ring_trace(x, y, labels, xaxis="x", yaxis="y", customdata=None) -> go.Scatter:
    """One ink ring per shortlisted country or plant, labelled directly."""
    return go.Scatter(
        x=x, y=y, text=labels, customdata=customdata,
        mode="markers+text", textposition="middle right",
        textfont=dict(size=12, color=config.INK),
        marker=dict(symbol="circle-dot", size=11, color="white",
                    line=dict(color=config.INK, width=2.2)),
        # Rings stay fully visible while a brush dims the other points.
        unselected=dict(marker=dict(opacity=1), textfont=dict(color=config.INK)),
        hoverinfo="skip", xaxis=xaxis, yaxis=yaxis, cliponaxis=False,
    )


def fmt_num(v: float) -> str:
    if v >= 100:
        return f"{v:,.0f}"
    if v >= 1:
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}".rstrip("0").rstrip(".")
    return f"{v:.2g}"
