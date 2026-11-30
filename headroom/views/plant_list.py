"""
View 6 · Plants in the region (T7).

Renewable plants of the focused country (or of the cells brushed in view 5),
largest first, with a card for one plant.
  * card    : name, source, capacity, yearly generation 2013-2019
              (ink = reported, hatched = modelled estimate)
  * table   : plant, capacity bar (grey = magnitude), commissioning year
Interaction: click a plant to show it in the card.

AI-assisted (Claude) for Group 61.
"""

import pandas as pd
from dash import html

from .. import config
from ..data import plants

ROWS = 9
EST_YEARS = range(2013, 2018)


def _year_bars(p):
    values = []
    for y in config.GEN_YEARS:
        rep = p.get(f"generation_gwh_{y}")
        est = p.get(f"estimated_generation_gwh_{y}") if y in EST_YEARS else None
        if rep == rep and rep is not None:
            values.append((y, rep, "reported"))
        elif est == est and est is not None:
            values.append((y, est, "modelled"))
    if not values:
        return html.Div("No generation data", className="muted small")
    vmax = max(max(v for _, v, _ in values), 1e-9)
    return html.Div(className="year-bars", children=[
        html.Div(className="year", title=f"{y}: {v:,.0f} GWh, {kind}", children=[
            html.Div(className="year-track", children=html.Div(
                className=f"year-bar {kind}", style={"height": f"{max(100 * v / vmax, 2):.0f}%"})),
            html.Div(str(y)[2:], className="year-label"),
        ]) for y, v, kind in values
    ])


def _card(p):
    reported = any(pd.notna(p[f"generation_gwh_{y}"]) for y in config.GEN_YEARS)
    gen_note = "reported" if reported else "modelled only"
    return html.Div(className="plant-card", style={"borderColor": config.SOURCE_COLOURS.get(p["primary_fuel"], "#999")},
                    children=[
        html.Div([
            html.Div(p["name"], className="plant-name"),
            html.Div(f"{p['primary_fuel']} · {p['capacity_mw']:,.0f} MW", className="muted"),
            html.Div(f"Generation: {gen_note}", className="muted"),
        ]),
        _year_bars(p),
    ])


def panel(iso, cells=None, plant_id=None):
    df = plants()
    df = df[(df["country"] == iso) & df["renewable"]]
    if cells is not None:
        from ..data import hexbin  # cell ids depend on the cell size, passed in as (km, ids)
        km, ids = cells
        _, binned, _ = hexbin(iso, km)
        keep = binned.loc[binned["cell"].isin(ids), "gppd_idnr"]
        df = df[df["gppd_idnr"].isin(keep)]
    if df.empty:
        return html.Div("No renewable plants here.", className="muted")

    top = df.nlargest(ROWS, "capacity_mw")
    chosen = df[df["gppd_idnr"] == plant_id]
    card_plant = (chosen if not chosen.empty else top.head(1)).iloc[0]
    mw_max = top["capacity_mw"].max()

    rows = []
    for _, p in top.iterrows():
        is_card = p["gppd_idnr"] == card_plant["gppd_idnr"]
        year = p["commissioning_year"]
        rows.append(html.Tr(id={"type": "plant", "id": p["gppd_idnr"]}, n_clicks=0,
                            className="row" + (" focus" if is_card else ""), children=[
            html.Td([html.Span(className="ring" if is_card else "dot",
                               style={} if is_card else {"background": config.SOURCE_COLOURS[p["primary_fuel"]]}),
                     p["name"]], className="col-plant"),
            html.Td(html.Div(className="mw-bar", style={"width": f"{100 * p['capacity_mw'] / mw_max:.0f}%"}),
                    title=f"{p['capacity_mw']:,.0f} MW"),
            html.Td(f"{year:.0f}" if year == year else "unknown",
                    className="year-cell" + ("" if year == year else " unknown")),
        ]))

    dated = df["commissioning_year"].notna().mean()
    note = ("None of these plants has a commissioning year in the data." if dated == 0
            else f"{dated:.0%} of these plants have a commissioning year.")
    header = f"{len(df):,} renewable plants · {df['capacity_mw'].sum() / 1000:,.1f} GW"
    return html.Div([
        _card(card_plant),
        html.Div(header, className="muted small list-head"),
        html.Table(className="plant-table", children=[
            html.Thead(html.Tr([html.Th("Plant"), html.Th("MW ▼"), html.Th("Year")])),
            html.Tbody(rows),
        ]),
        html.Div(note, className="muted small"),
    ])
