"""
View A · The needs against each other (T1, T2): one row of a scatterplot matrix.

Every pair of the three siting needs, side by side: renewable share of
capacity, renewable kW per person, and source diversity. Countries with at
least one renewable plant only.
  * mark    : point per country
  * x, y    : position on a common scale (log for kW per person)
  * ring    : shortlisted countries, labelled directly
Interaction: click a dot to add it to the shortlist; box- or lasso-select in
any panel to filter (the table's comparators become the brushed countries).

AI-assisted (Claude) for Group 61.
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .. import config
from ..data import screened
from .common import base_layout, range_axis, ring_trace, fmt_num

# (x column, y column, x title, y title, x log, y log)
PAIRS = [
    ("kw_pp", "ren_share", "Renewable kW per person (log)", "Renewable share", True, False),
    ("diversity", "ren_share", "Source diversity", "Renewable share", False, False),
    ("diversity", "kw_pp", "Source diversity", "Renewable kW per person (log)", False, True),
]


def _axis(c, col, title, log):
    vals = c[col][c[col] > 0] if log else c[col]
    lo, hi = float(vals.min()), float(vals.max())
    if col == "ren_share":
        return range_axis(0, 1, title, fmt=lambda v: f"{v:.0%}")
    if col == "diversity":
        return range_axis(0, 1, title, fmt=lambda v: f"{v:.0f}")
    return range_axis(lo, hi, title, log=log, fmt=fmt_num)


def figure(shortlist, brushed=None):
    c = screened()
    fig = make_subplots(rows=1, cols=3, horizontal_spacing=0.1)
    for i, (xc, yc, xt, yt, xl, yl) in enumerate(PAIRS, start=1):
        d = c
        if xl:
            d = d[d[xc] > 0]
        if yl:
            d = d[d[yc] > 0]
        selected = None
        if brushed is not None:
            selected = [k for k, iso in enumerate(d.index) if iso in set(brushed)]
        fig.add_trace(go.Scatter(
            x=d[xc], y=d[yc], customdata=np.array(d.index)[:, None],
            text=d["name"], mode="markers",
            marker=dict(size=6, color=config.GREY),
            selectedpoints=selected,
            selected=dict(marker=dict(color="#6b6f75")),
            unselected=dict(marker=dict(opacity=0.25)),
            hovertemplate=f"<b>%{{text}}</b><br>{xt}: %{{x:.2f}}<br>{yt}: %{{y:.2f}}<extra></extra>",
        ), row=1, col=i)
        s = d.loc[[iso for iso in shortlist if iso in d.index]]
        ax = "" if i == 1 else str(i)
        ring = ring_trace(s[xc], s[yc], s["name"], xaxis=f"x{ax}", yaxis=f"y{ax}")
        # Labels near the right edge go on the left so they do not run into the next panel.
        xs = np.log10(s[xc].clip(lower=1e-9)) if xl else s[xc]
        lo, hi = (np.log10(d[xc].min()), np.log10(d[xc].max())) if xl else (0, 1)
        ring.textposition = ["middle left" if (x - lo) / (hi - lo or 1) > 0.6 else "middle right" for x in xs]
        fig.add_trace(ring)
        fig.update_xaxes(_axis(c, xc, xt, xl), row=1, col=i)
        fig.update_yaxes(_axis(c, yc, yt, yl), row=1, col=i)
    fig.update_layout(base_layout(dragmode="select", clickmode="event+select",
                                  margin=dict(l=55, r=20, t=10, b=45)))
    return fig


def footnote(brushed=None, panels=()) -> str:
    n = len(screened())
    if brushed is None:
        return (f"{n} countries with renewable plants · hover a dot for its name · brush panels to "
                "filter; brushes in different panels combine (AND)")
    names = {1: "first", 2: "second", 3: "third"}
    where = ("the " + " and ".join(names[p] for p in panels) + (" plots" if len(panels) > 1 else " plot")
             if panels else "view A")
    return (f"Brushed in {where} (AND): {len(brushed)} of {n} countries · the rest stay grey "
            "in all three · double-click to clear")
