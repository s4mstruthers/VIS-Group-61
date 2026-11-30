"""
View 2 · More renewables than wealth predicts (T6).

Renewable kW per person against GDP per person, both log. The dashed line is a
least-squares log-log fit ("expected from GDP"); countries above it have more
renewable capacity per person than their wealth predicts.
  * mark    : point per country; dashed line for the fit
  * ring    : shortlisted countries
  * labels  : the strongest outliers on each side of the line
Interaction: click a dot to add it to the shortlist. Countries outside the
view-1 brush are dimmed.

AI-assisted (Claude) for Group 61. The fit is an assumption: another GDP model
moves the outliers. State it in the report.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .. import config
from ..data import countries, fit
from .common import base_layout, range_axis, ring_trace, fmt_num


def figure(shortlist, brushed=None):
    c = countries()
    d = c[(c["kw_pp"] > 0) & (c["gdp_pp"] > 0)]
    f = fit()

    fig = go.Figure()
    xs = np.array([d["gdp_pp"].min(), d["gdp_pp"].max()])
    fig.add_trace(go.Scatter(
        x=xs, y=10 ** (f["a"] + f["b"] * np.log10(xs)), mode="lines",
        line=dict(color="#333", width=1, dash="dash"), hoverinfo="skip",
    ))
    selected = None
    if brushed:
        selected = [k for k, iso in enumerate(d.index) if iso in set(brushed)]
    fig.add_trace(go.Scatter(
        x=d["gdp_pp"], y=d["kw_pp"], customdata=np.stack([d.index, d["kw_expected"]], axis=1),
        text=d["name"], mode="markers",
        marker=dict(size=6, color=config.GREY),
        selectedpoints=selected,
        selected=dict(marker=dict(color="#6b6f75")),
        unselected=dict(marker=dict(opacity=0.2)),
        hovertemplate=("<b>%{text}</b><br>GDP per person: US$ %{x:,.0f}"
                       "<br>Renewable kW per person: %{y:.3f}"
                       "<br>Expected from GDP: %{customdata[1]:.3f}<extra></extra>"),
    ))

    # Direct labels for the clearest outliers that are not already ringed.
    others = d.drop(index=[i for i in shortlist if i in d.index])
    big = others[others["capacity_gw"] >= 1]  # skip micro-states with noisy ratios
    label = pd.concat([_spread(big.sort_values("residual", ascending=False), config.LABEL_ABOVE),
                       _spread(big.sort_values("residual"), config.LABEL_BELOW)])
    fig.add_trace(go.Scatter(
        x=label["gdp_pp"], y=label["kw_pp"], text=label["name"], mode="text",
        textposition="middle left", textfont=dict(size=12, color="#444"), hoverinfo="skip",
    ))

    s = d.loc[[iso for iso in shortlist if iso in d.index]]
    fig.add_trace(ring_trace(s["gdp_pp"], s["kw_pp"], s["name"]))

    fig.add_annotation(x=np.log10(xs[0]), y=np.log10(10 ** (f["a"] + f["b"] * np.log10(xs[0]))),
                       text="expected from GDP", showarrow=False, xanchor="left", yanchor="top",
                       yshift=-4, font=dict(size=12, color="#444"))
    fig.update_layout(base_layout(
        dragmode="pan", clickmode="event",
        xaxis=range_axis(d["gdp_pp"].min(), d["gdp_pp"].max(), "GDP per person, US$ (log)",
                         log=True, fmt=fmt_num),
        yaxis=range_axis(d["kw_pp"].min(), d["kw_pp"].max(), "Renewable kW per person (log)",
                         log=True, fmt=fmt_num),
        margin=dict(l=55, r=70, t=10, b=45),
    ))
    return fig


def _spread(ranked, n, min_gap=0.25):
    """Take the first n countries whose labels would not sit on top of each other
    (closer than min_gap in both log10 x and log10 y)."""
    picked = []
    for iso, r in ranked.iterrows():
        x, y = np.log10(r["gdp_pp"]), np.log10(r["kw_pp"])
        if all(abs(x - px) > min_gap or abs(y - py) > min_gap for _, px, py in picked):
            picked.append((iso, x, y))
        if len(picked) == n:
            break
    return ranked.loc[[p[0] for p in picked]]


def footnote() -> str:
    from ..data import no_renewables
    f = fit()
    names = no_renewables()
    shown = ", ".join(names[:6]) + (" ..." if len(names) > 6 else "")
    return (f"Log-log fit over {f['n']} countries, R² {f['r2']:.2f}. "
            f"No renewable plants in the data: {shown}")
