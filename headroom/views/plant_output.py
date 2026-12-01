"""
View C · Plant output: level and yearly stability (T4).

Per renewable source, the distribution over plants of
  * capacity factor  = mean yearly generation / (capacity x 8,760 h)
  * year-to-year variation = coefficient of variation of the yearly CF
as Tufte quartile plots: thin line = 5th to 95th percentile (whiskers),
thick bar = middle half, gap = median. Beside each source: the selected
country's share of its renewable capacity in that source, so the reader can
apply the source behaviour to the country (with the US caveat in view).
Reported generation only, plants with three or more plausible years
(CF in (0, 1]).

AI-assisted (Claude) for Group 61. Yearly data only supports a yearly claim:
this is not round-the-clock firmness.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .. import config
from ..data import countries, plant_output, quartiles
from .common import base_layout

GAP = {"cf": 0.012, "variation": 0.012}   # half-width of the median gap, in axis units


def figure(focus=None):
    po = plant_output()
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.08,
                        subplot_titles=("Capacity factor", "Year-to-year variation"))
    sources = config.SOURCES[::-1]   # first source on top
    for col, (metric, xmax) in enumerate([("cf", 1.0), ("variation", 1.0)], start=1):
        for s in sources:
            vals = po.loc[po["source"] == s, metric].clip(upper=xmax)
            if vals.empty:
                continue
            q = quartiles(vals)
            colour = config.SOURCE_COLOURS[s]
            hover = (f"<b>{s}</b> · {len(vals):,} plants<br>5th {q['lo']:.2f} · Q1 {q['q1']:.2f} · "
                     f"median {q['med']:.2f} · Q3 {q['q3']:.2f} · 95th {q['hi']:.2f}<extra></extra>")
            g = GAP[metric]
            fig.add_trace(go.Scatter(x=[q["lo"], q["hi"]], y=[s, s], mode="lines",
                                     line=dict(color=colour, width=1.4), hovertemplate=hover),
                          row=1, col=col)
            fig.add_trace(go.Scatter(
                x=[q["q1"], max(q["q1"], q["med"] - g), None, min(q["q3"], q["med"] + g), q["q3"]],
                y=[s, s, None, s, s], mode="lines",
                line=dict(color=colour, width=8), hovertemplate=hover),
                row=1, col=col)
    counts = po["source"].value_counts()
    # The selected country's mix beside each source (links this view to the
    # selection, T4): its share of the country's renewable capacity.
    mix = {}
    if focus is not None and focus in countries().index:
        row = countries().loc[focus]
        name = row["name"].replace("United States of America", "United States")
        if row["ren_gw"] > 0:
            mix = {s: f"<br><b>{name}: {row[f'cap_{s}'] / row['ren_gw']:.0%}</b>" for s in sources}
    ticktext = [f"<span style='color:{config.SOURCE_COLOURS[s]}'>{s}</span><br>"
                f"<span style='color:#555'>{counts.get(s, 0):,} plants</span>{mix.get(s, '')}"
                for s in sources]
    fig.update_yaxes(tickvals=sources, ticktext=ticktext, showgrid=False, showline=False,
                     ticks="", tickfont=dict(size=12), row=1, col=1)
    fig.update_yaxes(showgrid=False, showline=False, ticks="", row=1, col=2)
    fig.update_yaxes(range=[-0.8, len(sources) - 0.5])   # room under the last row's labels
    fig.update_xaxes(range=[-0.02, 1.02], showgrid=False, zeroline=False, showline=False, ticks="",
                     tickvals=[0, 0.5, 1], tickfont=dict(size=12, color="#444"), fixedrange=True)
    fig.update_xaxes(ticktext=["0.0", "0.5", "1.0"], row=1, col=1)
    fig.update_xaxes(ticktext=["0%", "50%", "100%"], row=1, col=2)
    fig.update_yaxes(fixedrange=True)
    fig.update_annotations(font=dict(size=12, color=config.INK))
    fig.update_layout(base_layout(margin=dict(l=110, r=15, t=30, b=25)))
    return fig


def footnote() -> str:
    po = plant_output()
    us = (po["country"] == "USA").mean()
    return (f"Line: 5th to 95th percentile · bar: middle half · gap: median. "
            f"{len(po):,} plants with 3+ years of reported generation · {us:.0%} are in the US")
