"""
View B · How much of each number is reported (T5).

Two parts, both about trust in the data rather than the data itself:
  * per country (same rows as view D): the share of renewable capacity whose
    plants report output in any year 2013-2019. Ink = reported, hatched =
    modelled by WRI. The vertical line is the world share.
  * per source: how much of world capacity the database holds at all
    (WRI technical note, Table 2; constants in config.DATABASE_COVERAGE).
Interaction: follows the shortlist and the view-A brush, like view D; click a
row to add or focus the country.

AI-assisted (Claude) for Group 61. Built as HTML so the hatching matches view D.
"""

from dash import html

from .. import config
from ..data import world
from .country_table import table_rows


def _pct(v):
    return 0 if v != v else max(0.0, min(100.0, 100 * v))


def panel(shortlist, brushed=None, sort_key="ren_share"):
    rows = table_rows(shortlist, brushed, sort_key)
    w = world()
    ref = _pct(w["reported_share"])

    lines = []
    for iso, r in rows.iterrows():
        marked = iso in shortlist
        share = r["reported_share"]
        name = r["name"].replace("United States of America", "United States")
        lines.append(html.Div(id={"type": "rep-row", "iso": iso}, n_clicks=0, className="rep-row", children=[
            html.Div([html.Span(className="ring" if marked else "ring-space"), name], className="rep-name"),
            html.Div(className="rep-track", title=f"{name}: {_pct(share):.0f}% of {r['ren_gw']:,.1f} GW reports output",
                     children=[
                html.Div(className="rep-bar", style={"width": f"{_pct(share)}%"}),
                html.Div(className="rep-ref", style={"left": f"{ref}%"}),
            ]),
            html.Div(f"{share:.0%} reported" if share == share else "no renewables", className="rep-val"),
        ]))

    coverage = sorted(config.DATABASE_COVERAGE.items(), key=lambda kv: -kv[1])
    return html.Div([
        html.Div("Renewable capacity with reported output, 2013–2019", className="sub-head"),
        html.Div(lines, className="rep-rows"),
        html.Div(className="rep-axis", children=[
            html.Span(f"world: {w['reported_share']:.0%}", style={"left": f"{ref}%"}),
        ]),
        html.Div(className="note", children=[
            html.Span(className="lg-gen"), " reported ",
            html.Span(className="lg-mod"),
            f" modelled, not reported · in {w['nothing_reported']} of {w['n']} countries nothing is reported",
        ]),
        html.Div("How much of each source the database holds, share of world capacity",
                 className="sub-head second"),
        html.Div(className="coverage", children=[
            html.Div(className="cov", children=[
                html.Div(s, className="cov-name", style={"color": config.SOURCE_COLOURS[s]}),
                html.Div(className="cov-track", children=html.Div(
                    className="cov-bar", style={"width": f"{_pct(v)}%",
                                                "background": config.SOURCE_COLOURS[s]})),
                html.Div(f"{v:.0%}"),
            ]) for s, v in coverage
        ]),
        html.Div("Wind and solar are undercounted everywhere · WRI technical note, Table 2",
                 className="note"),
    ])
