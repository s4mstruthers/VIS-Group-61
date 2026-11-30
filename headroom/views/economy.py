"""
View 1 · Economy, scale and share (T1): one row of a scatterplot matrix.

Every pair of GDP, renewable GW and renewable share, side by side.
  * mark    : point per country
  * x, y    : position on a common scale (log for GDP and GW)
  * ring    : shortlisted countries, labelled directly
Interaction: click a dot to add it to the shortlist; box- or lasso-select in
any panel to filter (the table's comparators become the brushed countries).

AI-assisted (Claude) for Group 61.
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .. import config
from ..data import countries
from .common import base_layout, range_axis, ring_trace, fmt_num

# (x column, y column, x title, y title, x log, y log)
PAIRS = [
    ("gdp_bn", "ren_share", "GDP, US$ bn (log)", "Renewable share of capacity", True, False),
    ("gdp_bn", "ren_gw", "GDP, US$ bn (log)", "Renewable GW (log)", True, True),
    ("ren_gw", "ren_share", "Renewable GW (log)", "Renewable share", True, False),
]


def _axis(c, col, title, log):
    vals = c[col][c[col] > 0] if log else c[col]
    lo, hi = float(vals.min()), float(vals.max())
    if col == "ren_share":
        return range_axis(0, 1, title, fmt=lambda v: f"{v:.0%}")
    return range_axis(lo, hi, title, log=log, fmt=fmt_num)


def figure(shortlist, brushed=None):
    c = countries()
    fig = make_subplots(rows=1, cols=3, horizontal_spacing=0.09)
    for i, (xc, yc, xt, yt, xl, yl) in enumerate(PAIRS, start=1):
        d = c
        if xl:
            d = d[d[xc] > 0]
        if yl:
            d = d[d[yc] > 0]
        selected = None
        if brushed:
            selected = [k for k, iso in enumerate(d.index) if iso in set(brushed)]
        fig.add_trace(go.Scatter(
            x=d[xc], y=d[yc], customdata=np.array(d.index)[:, None],
            text=d["name"], mode="markers",
            marker=dict(size=6, color=config.GREY),
            selectedpoints=selected,
            selected=dict(marker=dict(color="#6b6f75")),
            unselected=dict(marker=dict(opacity=0.25)),
            hovertemplate=f"<b>%{{text}}</b><br>{xt}: %{{x:,.3~g}}<br>{yt}: %{{y:,.3~g}}<extra></extra>",
        ), row=1, col=i)
        s = d.loc[[iso for iso in shortlist if iso in d.index]]
        ax = "" if i == 1 else str(i)
        fig.add_trace(ring_trace(s[xc], s[yc], s["name"], xaxis=f"x{ax}", yaxis=f"y{ax}"))
        fig.update_xaxes(_axis(c, xc, xt, xl), row=1, col=i)
        fig.update_yaxes(_axis(c, yc, yt, yl), row=1, col=i)
    fig.update_layout(base_layout(dragmode="select", clickmode="event+select",
                                  margin=dict(l=55, r=20, t=10, b=45)))
    return fig
