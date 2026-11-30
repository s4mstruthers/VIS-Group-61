"""
View 4 · What countries build, and generate (T2, T4).

One row per country: the shortlist first, then comparators (default list, or
the countries brushed in view 1).
  * Renewable share : bullet graph, bar = share, tick = world median
  * kW per person   : bullet graph, bar = renewable kW per person,
                      tick = what GDP per person predicts (view 2's line)
  * Diversity       : grey bar, 1 - Herfindahl of the renewable mix (scaled)
  * one column per source: capacity in GW (bar in the source hue) above
    generation in TWh (ink bar if reported, hatched if modelled)
Every source column has its own scale; no bar means no data.
Interaction: click a row to add or focus the country; click a header to sort.

AI-assisted (Claude) for Group 61. Built as plain HTML so the group can edit
it with CSS rather than Plotly.
"""

from dash import html

from .. import config
from ..data import countries, world_median_share

SORTS = {
    "ren_share": "Renewable share",
    "kw_pp": "kW per person",
    "diversity": "Diversity",
}


def _pct(v, vmax):
    if vmax <= 0 or v != v:  # NaN check
        return 0
    return max(0.0, min(100.0, 100 * v / vmax))


def _bullet(value, ref, vmax, title):
    return html.Div(className="bullet", title=title, children=[
        html.Div(className="bullet-bar", style={"width": f"{_pct(value, vmax)}%"}),
        html.Div(className="bullet-tick", style={"left": f"{_pct(ref, vmax)}%"}),
    ])


def _source_cell(row, s, cap_max, gen_max):
    cap, gen, rep = row[f"cap_{s}"], row[f"gen_{s}"], row[f"rep_{s}"]
    if cap <= 0:
        return html.Td(className="src")
    gen_ok = gen == gen and gen > 0
    title = (f"{s}: {cap:,.1f} GW capacity · "
             + (f"{gen:,.1f} TWh in {config.GEN_YEAR}, {'reported' if rep else 'modelled'}"
                if gen_ok else "no generation data"))
    return html.Td(className="src", title=title, children=[
        html.Div(className="src-cap", style={"width": f"{max(_pct(cap, cap_max), 1.5)}%",
                                             "background": config.SOURCE_COLOURS[s]}),
        html.Div(className="src-gen " + ("reported" if rep else "modelled"),
                 style={"width": f"{max(_pct(gen, gen_max), 1.5) if gen_ok else 0}%"}),
    ])


def table(shortlist, focus, brushed=None, sort_key="ren_share"):
    c = countries()
    short = [i for i in shortlist if i in c.index]
    pool = [i for i in (brushed or config.COMPARATORS) if i in c.index and i not in short]
    if brushed:  # the brush can hold many countries; keep the largest renewable fleets
        pool = c.loc[pool].nlargest(config.TABLE_ROWS - len(short), "ren_gw").index.tolist()
    else:
        pool = pool[: max(config.TABLE_ROWS - len(short), 0)]
    rest = c.loc[pool].sort_values(sort_key, ascending=False).index.tolist()
    rows = c.loc[short + rest]

    median = world_median_share()
    kw_max = float(rows[["kw_pp", "kw_expected"]].max().max())
    cap_max = {s: float(rows[f"cap_{s}"].max()) for s in config.SOURCES}
    gen_max = {s: float(rows[f"gen_{s}"].max(skipna=True) or 0) for s in config.SOURCES}

    def header(key, label):
        arrow = " ▼" if key == sort_key else ""
        return html.Th(html.Button(label + arrow, id={"type": "sort", "key": key},
                                   className="sort-btn" + (" active" if key == sort_key else "")))

    head = html.Tr([
        html.Th("Country", className="col-country"),
        header("ren_share", "Renewable share"),
        header("kw_pp", "kW per person"),
        header("diversity", "Diversity"),
        *[html.Th([html.Span("●", style={"color": config.SOURCE_COLOURS[s]}), f" {s}"],
                  className="src-head") for s in config.SOURCES],
    ])

    body = []
    for iso, r in rows.iterrows():
        marked = iso in short
        name = r["name"].replace("United States of America", "United States")
        body.append(html.Tr(
            id={"type": "row", "iso": iso}, n_clicks=0,
            className="row" + (" shortlisted" if marked else "") + (" focus" if iso == focus else ""),
            children=[
                html.Td([html.Span(className="ring" if marked else "ring-space"), name],
                        className="col-country"),
                html.Td(_bullet(r["ren_share"], median, 1.0,
                                f"{r['ren_share']:.0%} renewable · world median {median:.0%}")),
                html.Td(_bullet(r["kw_pp"], r["kw_expected"], kw_max,
                                f"{r['kw_pp']:.2f} kW per person · expected from GDP {r['kw_expected']:.2f}")),
                html.Td(html.Div(className="div-bar",
                                 style={"width": f"{_pct(r['diversity'], 1.0)}%"}),
                        title=f"Diversity {r['diversity']:.2f}" if r["diversity"] == r["diversity"] else "No renewables"),
                *[_source_cell(r, s, cap_max[s], gen_max[s]) for s in config.SOURCES],
            ],
        ))
    return html.Table(className="country-table", children=[html.Thead(head), html.Tbody(body)])


def legend():
    return html.Div(className="table-legend", children=[
        html.Div([html.Span(className="lg-bar"), " bar ",
                  html.Span(className="lg-tick"), " share: world median · kW: expected from GDP"]),
        html.Div([
            html.Div([html.Span(className="lg-cap"), " capacity, GW  ",
                      html.Span(className="lg-gen"), f" reported generation, TWh {config.GEN_YEAR}  ",
                      html.Span(className="lg-mod"), " modelled, not reported"]),
            html.Div("Each source column has its own scale · no bar: no data · "
                     "fossil left out so grey keeps one meaning", className="muted"),
        ]),
    ])
