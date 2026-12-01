"""
Siting screen: where is renewable power strong enough to study for a new data centre?

Prototype of the v5 siting mock-up. Run: `python siting_app.py`, then open
http://127.0.0.1:8051 (the map prototype in app.py keeps port 8050).

Six linked views (see headroom/views/, one file each):
  A The needs against each other   T1 T2   brush panels -> filters views B and D;
                                           brushes in different panels combine (AND)
  B How much of each number is reported   T5
  C Plant output: level and yearly stability   T4
  D What countries build, and generate   T3
  E Where in the country   T6   brush cells -> view F lists their plants
  F Plants in the region   T7
  Export shortlist button   T1 (keep the shortlist for hand-over)
Task numbers follow the group's final list, T1 to T7; T2 is the high-level task.
Click any country dot or table row to add it to the shortlist; the most
recently added or clicked country is the one views E and F show.

AI-assisted (Claude) for Group 61, built on vis_tool/data.py. Mark your own
changes per file as the README asks.
"""

from pathlib import Path

from dash import ALL, Dash, Input, Output, State, ctx, dcc, html, no_update

from headroom import config
from headroom.data import countries, hexbin, screened
from headroom.views import country_table, economy, hex_map, plant_list, plant_output, reporting

app = Dash(
    __name__,
    title="Siting screen",
    assets_folder=str(Path(__file__).parent / "headroom" / "assets"),
    external_stylesheets=[
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap"
    ],
)

C = countries()
GRAPH_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["toImage", "autoScale2d"]}


def view(number, title, tasks, body, note=None, extra=None, cls=""):
    return html.Section(className=f"view {cls}", children=[
        html.Div(className="view-head", children=[
            html.H2(f"{number} · {title}"), html.Span(tasks, className="tasks"), extra,
        ]),
        body,
        html.Div(note, className="note") if note is not None else None,
    ])


legend = html.Div(className="legend", children=[
    *[html.Span([html.Span("●", style={"color": config.SOURCE_COLOURS[s]}), f" {s}"]) for s in config.SOURCES],
    html.Span([html.Span(className="lg-mod"), " modelled"]),
])

app.layout = html.Div(id="page", children=[
    dcc.Store(id="shortlist", data=config.DEFAULT_SHORTLIST),
    dcc.Store(id="focus", data=config.DEFAULT_SHORTLIST[0]),
    dcc.Store(id="sort", data="ren_share"),
    dcc.Store(id="plant", data=None),
    dcc.Store(id="brushes", data={}),   # view A: {panel: {"isos": [...], "range": {...}}}
    dcc.Download(id="download"),

    html.Header(children=[
        html.Div(className="title-row", children=[
            html.H1("Siting screen"),
            html.Span("Where is renewable power strong enough to study for a new data centre?",
                      className="question"),
            legend,
        ]),
        html.Div(className="title-row sub", children=[
            html.Span("SHORTLIST", className="label"),
            html.Div(id="chips", className="chips"),
            html.Span("click any dot or row to add · brush view A to filter; brushes in different panels combine", className="muted"),
            html.Button(["Export shortlist ↓", html.Span("T1", className="tasks")], id="export",
                        className="export-btn"),
            html.Span("GPPD v1.3 · Natural Earth population and 1:50m boundaries · WRI coverage note", className="muted right"),
        ]),
    ]),

    html.Div(className="grid", children=[
        view("A", "The needs against each other", ["T1 · ", html.B("T2 (high)"), " · every pair of the three"],
             dcc.Graph(id="v1", config=GRAPH_CONFIG, className="g-v1"),
             note=html.Span(id="v1-note"), cls="v1"),
        view("B", "How much of each number is reported", "T5", html.Div(id="v2"), cls="v2"),
        view("C", "Plant output: level and yearly stability", "T4 · reported plants",
             dcc.Graph(id="v3", config=GRAPH_CONFIG, className="g-v3"),
             note=plant_output.footnote(), cls="v3"),
        view("D", "What countries build, and generate", "T3",
             html.Div([html.Div(id="v4"), country_table.legend()]), cls="v4"),
        view("E", "Where in the country", "T6", html.Div(className="map-wrap", children=[
                dcc.Graph(id="v5", config=GRAPH_CONFIG, className="g-v5"),
                html.Div(id="v5-brush", className="map-brush"),
                html.Div(id="v5-caption", className="map-caption"),
            ]),
             note=html.Span([html.Span(className="hex dark"), html.Span(className="hex light"),
                             " main source holds 80%+ of the cell · less · grey: not renewable · ",
                             html.Span(id="v5-size")]),
             extra=dcc.Dropdown(id="hex-km", options=[{"label": f"{k} km cells", "value": k}
                                                       for k in config.HEX_SIZES_KM],
                                value=config.DEFAULT_HEX_KM, clearable=False, searchable=False,
                                className="hex-km"),
             cls="v5"),
        view("F", "Plants in the region", "T7", html.Div(id="v6"), cls="v6"),
    ]),
])


# --------------------------------------------------------------------------- #
# Shortlist and focus
# --------------------------------------------------------------------------- #
def _iso_from_click(click):
    if not click or not click.get("points"):
        return None
    cd = click["points"][0].get("customdata")
    if isinstance(cd, list) and cd and cd[0] in C.index:
        return cd[0]
    return None


@app.callback(
    Output("shortlist", "data"), Output("focus", "data"),
    Input("v1", "clickData"),
    Input({"type": "row", "iso": ALL}, "n_clicks"),
    Input({"type": "rep-row", "iso": ALL}, "n_clicks"),
    Input({"type": "chip", "iso": ALL}, "n_clicks"),
    Input({"type": "chip-x", "iso": ALL}, "n_clicks"),
    State("shortlist", "data"), State("focus", "data"),
    prevent_initial_call=True,
)
def update_shortlist(click1, _rows, _rep_rows, _chips, _xs, shortlist, focus):
    trig = ctx.triggered_id
    if trig is None or not ctx.triggered[0]["value"]:
        return no_update, no_update   # pattern inputs re-render with n_clicks 0
    shortlist = list(shortlist)
    if trig == "v1":
        iso = _iso_from_click(click1)
    else:
        iso = trig["iso"]
    if iso is None:
        return no_update, no_update
    if isinstance(trig, dict) and trig["type"] == "chip-x":
        shortlist = [i for i in shortlist if i != iso]
        if focus == iso:
            focus = shortlist[0] if shortlist else focus
        return shortlist, focus
    if iso not in shortlist:
        shortlist.append(iso)
    return shortlist, iso


@app.callback(Output("chips", "children"), Input("shortlist", "data"), Input("focus", "data"))
def chips(shortlist, focus):
    out = []
    for iso in shortlist:
        name = C.loc[iso, "name"].replace("United States of America", "United States")
        out.append(html.Span(className="chip" + (" focus" if iso == focus else ""), children=[
            html.Button([html.Span(className="ring"), name], id={"type": "chip", "iso": iso},
                        n_clicks=0, className="chip-name", title="Show in views E and F"),
            html.Button("×", id={"type": "chip-x", "iso": iso}, n_clicks=0,
                        className="chip-x", title="Remove from shortlist"),
        ]))
    return out


# --------------------------------------------------------------------------- #
# View A brush -> views A, B and D
# --------------------------------------------------------------------------- #
PANEL_OF_AXIS = {"x": "0", "x2": "1", "x3": "2"}


def _inside(px, py, poly_x, poly_y):
    """Ray casting point-in-polygon test (for lasso brushes)."""
    inside = False
    j = len(poly_x) - 1
    for i in range(len(poly_x)):
        if (poly_y[i] > py) != (poly_y[j] > py) and \
                px < (poly_x[j] - poly_x[i]) * (py - poly_y[i]) / (poly_y[j] - poly_y[i]) + poly_x[i]:
            inside = not inside
        j = i
    return inside


@app.callback(Output("brushes", "data"), Input("v1", "selectedData"), State("brushes", "data"),
              prevent_initial_call=True)
def update_brushes(sel, brushes):
    """Keep one brush per panel; a new box or lasso in a panel replaces that
    panel's brush. Double-click (no selection) clears them all.

    The countries inside a brush are computed from its range (data units), not
    from Plotly's point list, because Plotly can report points of several
    selections at once.
    """
    if not sel:
        return {}
    brushes = dict(brushes or {})
    shape = sel.get("range") or sel.get("lassoPoints") or {}
    for axis, panel in PANEL_OF_AXIS.items():
        if axis not in shape:
            continue
        suffix = axis[1:]
        new = {"kind": "range" if "range" in sel else "lasso",
               "x": shape[axis], "y": shape[f"y{suffix}"]}
        if brushes.get(panel, {}).get("x") == new["x"] and brushes.get(panel, {}).get("y") == new["y"]:
            continue   # unchanged brush of another panel
        xcol, ycol = economy.PAIRS[int(panel)][:2]
        d = screened()
        if new["kind"] == "range":
            (x0, x1), (y0, y1) = sorted(new["x"]), sorted(new["y"])
            hit = d[d[xcol].between(x0, x1) & d[ycol].between(y0, y1)].index
        else:
            hit = [iso for iso, x, y in zip(d.index, d[xcol], d[ycol]) if _inside(x, y, new["x"], new["y"])]
        new["isos"] = sorted(hit)
        brushes[panel] = new
    return brushes


def brushed(brushes):
    """Countries inside every panel's brush (AND), or None when nothing is brushed."""
    if not brushes:
        return None
    sets = [set(b["isos"]) for b in brushes.values()]
    return sorted(set.intersection(*sets))


@app.callback(Output("v1", "figure"), Input("shortlist", "data"), Input("brushes", "data"))
def draw_v1(shortlist, brushes):
    return economy.figure(shortlist, brushed(brushes))


@app.callback(Output("v1-note", "children"), Input("brushes", "data"))
def note_v1(brushes):
    return economy.footnote(brushed(brushes), sorted(int(k) + 1 for k in (brushes or {})))


@app.callback(Output("v2", "children"), Input("shortlist", "data"), Input("brushes", "data"),
              Input("sort", "data"))
def draw_v2(shortlist, brushes, sort_key):
    return reporting.panel(shortlist, brushed(brushes), sort_key)


@app.callback(Output("v3", "figure"), Input("focus", "data"))
def draw_v3(focus):
    return plant_output.figure(focus)


@app.callback(Output("sort", "data"), Input({"type": "sort", "key": ALL}, "n_clicks"),
              prevent_initial_call=True)
def set_sort(_):
    if ctx.triggered_id is None or not ctx.triggered[0]["value"]:
        return no_update
    return ctx.triggered_id["key"]


@app.callback(Output("v4", "children"), Input("shortlist", "data"), Input("focus", "data"),
              Input("brushes", "data"), Input("sort", "data"))
def draw_v4(shortlist, focus, brushes, sort_key):
    return country_table.table(shortlist, focus, brushed(brushes), sort_key)


# --------------------------------------------------------------------------- #
# Views E and F
# --------------------------------------------------------------------------- #
@app.callback(Output("v5", "figure"), Output("v5-caption", "children"), Output("v5", "selectedData"),
              Output("v5-size", "children"),
              Input("focus", "data"), Input("hex-km", "value"), State("shortlist", "data"))
def draw_v5(focus, km, shortlist):
    name = C.loc[focus, "name"]
    rank = "the first shortlisted country" if shortlist and shortlist[0] == focus else "the focused country"
    # A new country or cell size starts with no brush.
    return hex_map.figure(focus, km), f"{name}, {rank}", None, hex_map.size_note(focus, km)


@app.callback(Output("v6", "children"), Output("v5-brush", "children"),
              Input("focus", "data"), Input("hex-km", "value"), Input("v5", "selectedData"),
              Input("plant", "data"))
def draw_v6(focus, km, sel, plant_id):
    cells = None
    caption = None
    if sel and sel.get("points"):
        ids = [p["customdata"][0] for p in sel["points"] if isinstance(p.get("customdata"), list)]
        if ids:
            cells = (km, ids)
            _, binned, _ = hexbin(focus, km)
            b = binned[binned["cell"].isin(ids) & binned["renewable"]]
            caption = [html.B("Brushed:"), html.Br(), f"{len(b):,} renewable plants", html.Br(),
                       f"{b['capacity_mw'].sum() / 1000:,.1f} GW"]
    return plant_list.panel(focus, cells, plant_id), caption


@app.callback(Output("plant", "data"), Input({"type": "plant", "id": ALL}, "n_clicks"),
              Input("focus", "data"), prevent_initial_call=True)
def pick_plant(_, __):
    if ctx.triggered_id == "focus":
        return None
    if ctx.triggered_id is None or not ctx.triggered[0]["value"]:
        return no_update
    return ctx.triggered_id["id"]


# --------------------------------------------------------------------------- #
# Export the shortlist
# --------------------------------------------------------------------------- #
@app.callback(Output("download", "data"), Input("export", "n_clicks"), State("shortlist", "data"),
              prevent_initial_call=True)
def export(_, shortlist):
    cols = ["name", "ren_share", "ren_gw", "kw_pp", "diversity",
            "reported_share", "pop_est"] + [f"cap_{s}" for s in config.SOURCES] \
        + [f"gen_{s}" for s in config.SOURCES] + [f"rep_{s}" for s in config.SOURCES]
    out = C.loc[[i for i in shortlist if i in C.index], cols]
    return dcc.send_data_frame(out.to_csv, "headroom_shortlist.csv")


if __name__ == "__main__":
    app.run(debug=False, port=8051)
