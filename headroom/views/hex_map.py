"""
View 5 · Where in the country (T6).

The focused country's plants binned into fixed-size hexagons (default 50 km).
  * mark    : hexagon (area = fixed, so size carries no data)
  * hue     : main source of the cell by capacity; grey when it is not renewable
  * lightness (two steps only): main source holds 80 %+ of the cell, or less
Interaction: box- or lasso-select cells; view 6 lists the plants inside.

AI-assisted (Claude) for Group 61.
"""

import numpy as np
import plotly.graph_objects as go

from .. import config
from ..data import hexbin
from .common import base_layout


def _cell_colour(main, share):
    if main not in config.SOURCES:
        return config.NON_RENEWABLE
    return config.SOURCE_COLOURS[main] if share >= config.DOMINANT_SHARE else config.SOURCE_TINTS[main]


def _hexagon(cx, cy, radius):
    # Pointy-top hexagon, shrunk 8 % so neighbouring cells keep a white seam.
    angles = np.deg2rad(np.arange(30, 391, 60))
    rr = radius * 0.92
    return list(cx + rr * np.cos(angles)), list(cy + rr * np.sin(angles))


def figure(iso, km):
    cells, _, radius = hexbin(iso, km)
    fig = go.Figure()
    if cells.empty:
        fig.add_annotation(text="No plants in the data", showarrow=False,
                           xref="paper", yref="paper", x=0.5, y=0.5)
        fig.update_layout(base_layout(xaxis=dict(visible=False), yaxis=dict(visible=False)))
        return fig

    cells = cells.assign(colour=[_cell_colour(m, s) for m, s in zip(cells["main"], cells["main_share"])])
    # One filled trace per colour; polygons separated by None.
    for colour, group in cells.groupby("colour"):
        xs, ys = [], []
        for cx, cy in zip(group["cx"], group["cy"]):
            hx, hy = _hexagon(cx, cy, radius)
            xs += hx + [None]
            ys += hy + [None]
        fig.add_trace(go.Scatter(x=xs, y=ys, fill="toself", fillcolor=colour, mode="lines",
                                 line=dict(width=0, color=colour), hoverinfo="skip"))
    # Invisible points at cell centres carry the hover and make cells selectable.
    fig.add_trace(go.Scatter(
        x=cells["cx"], y=cells["cy"], mode="markers", customdata=cells[["cell"]].to_numpy(),
        marker=dict(size=max(4, 120 / max(len(cells) ** 0.5, 1)), opacity=0.01, color="black"),
        text=[f"{p} plants · {mw:,.0f} MW<br>main: {m} ({s:.0%})"
              for p, mw, m, s in zip(cells["plants"], cells["mw"], cells["main"], cells["main_share"])],
        hovertemplate="%{text}<extra></extra>",
        selected=dict(marker=dict(opacity=0.01)), unselected=dict(marker=dict(opacity=0.01)),
    ))
    fig.update_layout(base_layout(
        dragmode="select", margin=dict(l=5, r=5, t=5, b=5),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1),
        uirevision=f"{iso}-{km}",   # a new country or cell size resets zoom and brush
    ))
    return fig
