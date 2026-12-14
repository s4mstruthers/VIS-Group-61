"""
View E · Where in the country (T6).

The focused country's plants binned into fixed-size hexagons (default 50 km).
  * mark    : hexagon on a fixed grid (position = where)
  * size    : hexagon AREA = capacity in the cell; the largest cell fills its
              slot. Cells below MIN_AREA keep that minimum so they stay visible.
  * hue     : main source of the cell by capacity; grey when it is not renewable
  * lightness (two steps only): main source holds 80 %+ of the cell, or less
  * outline : thin pale country border (Natural Earth 1:50m), no fill, under
              the cells; parts far from any plant (e.g. remote islands) are left out
Interaction: box- or lasso-select cells; view F lists the plants inside.

AI-assisted (Claude) for Group 61.
"""

import numpy as np
import plotly.graph_objects as go

from .. import config
from ..boundaries import rings
from ..data import hexbin, wrap_lon
from .common import base_layout


def _cell_colour(main, share):
    if main not in config.SOURCES:
        return config.NON_RENEWABLE
    return config.SOURCE_COLOURS[main] if share >= config.DOMINANT_SHARE else config.SOURCE_TINTS[main]


MIN_AREA = 0.05   # smallest drawn area, as a share of a full cell


def _hexagon(cx, cy, radius, area=1.0):
    # Pointy-top hexagon, shrunk 8 % so neighbouring cells keep a white seam,
    # then scaled so its area is proportional to `area` (radius ~ sqrt(area)).
    angles = np.deg2rad(np.arange(30, 391, 60))
    rr = radius * 0.92 * np.sqrt(max(area, MIN_AREA))
    return list(cx + rr * np.cos(angles)), list(cy + rr * np.sin(angles))


OUTLINE_COLOUR = "#c4c7cc"
OUTLINE_MARGIN_KM = 300   # keep outline parts within this distance of the plants


def _outline_trace(iso, binned):
    """The country border in the same local projection as the cells."""
    lat0 = np.deg2rad(binned["latitude"].mean())
    lon0 = binned["longitude"].median()
    kx, ky = 111.32 * np.cos(lat0), 110.57
    x0, x1 = binned["x"].min() - OUTLINE_MARGIN_KM, binned["x"].max() + OUTLINE_MARGIN_KM
    y0, y1 = binned["y"].min() - OUTLINE_MARGIN_KM, binned["y"].max() + OUTLINE_MARGIN_KM
    xs, ys = [], []
    for ring in rings(iso):
        rx = list(wrap_lon([lon for lon, _ in ring], lon0) * kx)
        ry = [lat * ky for _, lat in ring]
        if max(rx) < x0 or min(rx) > x1 or max(ry) < y0 or min(ry) > y1:
            continue
        xs += rx + [None]
        ys += ry + [None]
    if not xs:
        return None
    return go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=OUTLINE_COLOUR, width=0.8),
                      hoverinfo="skip")


def figure(iso, km):
    cells, binned, radius = hexbin(iso, km)
    fig = go.Figure()
    if cells.empty:
        fig.add_annotation(text="No plants in the data", showarrow=False,
                           xref="paper", yref="paper", x=0.5, y=0.5)
        fig.update_layout(base_layout(xaxis=dict(visible=False), yaxis=dict(visible=False)))
        return fig

    outline = _outline_trace(iso, binned)
    if outline is not None:
        fig.add_trace(outline)   # first trace, so it sits under the cells

    cells = cells.assign(colour=[_cell_colour(m, s) for m, s in zip(cells["main"], cells["main_share"])],
                         area=cells["mw"] / cells["mw"].max())
    # One filled trace per colour; polygons separated by None.
    for colour, group in cells.groupby("colour"):
        xs, ys = [], []
        for cx, cy, area in zip(group["cx"], group["cy"], group["area"]):
            hx, hy = _hexagon(cx, cy, radius, area)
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


def size_note(iso, km) -> str:
    cells, _, _ = hexbin(iso, km)
    if cells.empty:
        return ""
    return f"area = capacity · largest cell {cells['mw'].max():,.0f} MW"
