"""
Entry point: `python app.py`, then open the printed http://127.0.0.1:8050 link.

Layout: control panel on the left; map on top right; fleet-age profile and
fuel mix below it. All views are linked:
  * lasso/box select on the map     -> fleet-age and fuel-mix show only that selection
  * box-select years in fleet age   -> map highlights plants from those years
  * click a fuel in the fuel mix    -> map highlights that fuel; fleet age filters to it
  * global filters (left)           -> apply to every view

Scaffold written with AI assistance (Claude) for Group 61, adapted from the
Dash/Plotly template provided by the course. Mark your own additions per file.
"""

import pandas as pd
from dash import ctx, html, no_update
from dash.dependencies import Input, Output

from vis_tool.data import load_plants
from vis_tool.main import app
from vis_tool.views.fleet_age import FleetAge
from vis_tool.views.fuel_mix import FuelMix
from vis_tool.views.menu import make_menu_layout
from vis_tool.views.plant_map import PlantMap

plants = load_plants()

plant_map = PlantMap("Plant map", plants)
fleet_age = FleetAge("Fleet age", plants)
fuel_mix = FuelMix("Fuel mix", plants)

app.layout = html.Div(
    id="app-container",
    children=[
        html.Div(id="left-column", className="three columns", children=make_menu_layout()),
        html.Div(
            id="right-column",
            className="nine columns",
            children=[
                plant_map,
                html.Div(className="row", children=[
                    html.Div(className="six columns", children=fleet_age),
                    html.Div(className="six columns", children=fuel_mix),
                ]),
            ],
        ),
    ],
)


# --------------------------------------------------------------------------- #
# Helpers that turn Dash selection payloads into boolean masks over `plants`
# --------------------------------------------------------------------------- #
def filter_mask(fuel_classes, min_log_capacity, confidences) -> pd.Series:
    """Global filters from the control panel."""
    return (
        plants["fuel_class"].isin(fuel_classes or [])
        & (plants["log10_capacity"] >= (min_log_capacity or 0))
        & plants["confidence_2017"].astype(str).isin(confidences or [])
    )


def map_selection_mask(selected_data):
    """Plants brushed on the map (row indices travel in customdata[0])."""
    if not selected_data or not selected_data.get("points"):
        return None
    idx = [int(p["customdata"][0]) for p in selected_data["points"]
           if isinstance(p.get("customdata"), list)]
    return plants.index.isin(idx) if idx else None


def year_selection_mask(selected_data):
    """Plants whose commissioning year falls in the brushed 5-year bins."""
    if not selected_data or not selected_data.get("points"):
        return None
    bins = [p["y"] for p in selected_data["points"]]
    lo, hi = min(bins), max(bins) + 5
    return (plants["commissioning_year"] >= lo) & (plants["commissioning_year"] < hi)


def fuel_click(click_data):
    """Fuel group clicked in the fuel-mix chart, or None."""
    if not click_data or not click_data.get("points"):
        return None
    return click_data["points"][0]["y"]


def combine(*masks):
    """AND together the masks that are not None; None if all are None."""
    active = [m for m in masks if m is not None]
    if not active:
        return None
    out = active[0]
    for m in active[1:]:
        out = out & m
    return pd.Series(out, index=plants.index)


FILTERS = [
    Input("filter-fuel-class", "value"),
    Input("filter-min-capacity", "value"),
    Input("filter-confidence", "value"),
]


# --------------------------------------------------------------------------- #
# Callbacks (one per view; each view listens to the *other* views' selections)
# --------------------------------------------------------------------------- #
@app.callback(
    Output(plant_map.html_id, "figure"),
    *FILTERS,
    Input(fleet_age.html_id, "selectedData"),
    Input(fuel_mix.html_id, "clickData"),
)
def update_map(fuel_classes, min_cap, confidences, age_sel, fuel_clicked):
    visible = filter_mask(fuel_classes, min_cap, confidences)
    fuel = fuel_click(fuel_clicked)
    highlight = combine(
        year_selection_mask(age_sel),
        (plants["fuel_group"] == fuel) if fuel else None,
    )
    return plant_map.update(visible, highlight)


@app.callback(
    Output(fleet_age.html_id, "figure"),
    *FILTERS,
    Input(plant_map.html_id, "selectedData"),
    Input(fuel_mix.html_id, "clickData"),
)
def update_fleet_age(fuel_classes, min_cap, confidences, map_sel, fuel_clicked):
    mask = filter_mask(fuel_classes, min_cap, confidences)
    fuel = fuel_click(fuel_clicked)
    extra = combine(map_selection_mask(map_sel),
                    (plants["fuel_group"] == fuel) if fuel else None)
    if extra is not None:
        mask = mask & extra
    return fleet_age.update(mask)


@app.callback(
    Output(fuel_mix.html_id, "figure"),
    *FILTERS,
    Input(plant_map.html_id, "selectedData"),
    Input(fleet_age.html_id, "selectedData"),
    Input(fuel_mix.html_id, "clickData"),
)
def update_fuel_mix(fuel_classes, min_cap, confidences, map_sel, age_sel, fuel_clicked):
    mask = filter_mask(fuel_classes, min_cap, confidences)
    extra = combine(map_selection_mask(map_sel), year_selection_mask(age_sel))
    if extra is not None:
        mask = mask & extra
    return fuel_mix.update(mask, fuel_click(fuel_clicked))


@app.callback(
    Output(plant_map.html_id, "selectedData"),
    Output(fleet_age.html_id, "selectedData"),
    Output(fuel_mix.html_id, "clickData"),
    Input("clear-selection", "n_clicks"),
    prevent_initial_call=True,
)
def clear_selections(_):
    """Reset every brush/click so all views show the full (filtered) data again."""
    if ctx.triggered_id == "clear-selection":
        return None, None, None
    return no_update, no_update, no_update


if __name__ == "__main__":
    app.run(debug=False, dev_tools_ui=False)
