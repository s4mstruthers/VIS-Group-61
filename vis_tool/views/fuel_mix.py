"""
Fuel mix in two lenses: share of plants vs share of capacity.

Why two lenses: in this data the two disagree sharply (solar is ~31 % of plants
but ~3 % of capacity; coal is ~7 % of plants but ~34 % of capacity). Showing
both side by side makes that difference visible instead of hiding it.

Encoding (starting point, to be justified in the report):
  * mark    : bar
  * y       : fuel group (categorical key, fixed order)
  * x       : percentage (quantitative -> length on a common scale)
  * colour  : fuel group (same fixed mapping as every other view)
  * layout  : two small multiples sharing the fuel axis (plants | capacity)
Interaction: click a fuel to highlight its plants in the map.

Scaffold written with AI assistance (Claude) for Group 61.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import dcc, html

from .. import config


class FuelMix(html.Div):
    def __init__(self, name: str, plants):
        self.html_id = name.lower().replace(" ", "-")
        self.plants = plants
        super().__init__(
            className="graph_card",
            children=[html.H6(name), dcc.Graph(id=self.html_id, style={"height": "380px"})],
        )

    def update(self, mask, selected_fuel=None):
        data = self.plants[mask]
        counts = data["fuel_group"].value_counts().reindex(config.FUEL_ORDER, fill_value=0)
        capacity = data.groupby("fuel_group", observed=False)["capacity_mw"].sum() \
            .reindex(config.FUEL_ORDER, fill_value=0)
        pct_plants = 100 * counts / max(counts.sum(), 1)
        pct_capacity = 100 * capacity / max(capacity.sum(), 1)

        colours = [config.FUEL_COLOURS[f] for f in config.FUEL_ORDER]
        if selected_fuel:   # de-emphasise the fuels that are not selected
            colours = [c if f == selected_fuel else config.MUTED_GREY
                       for f, c in zip(config.FUEL_ORDER, colours)]

        fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                            subplot_titles=("% of plants", "% of capacity"))
        for col, (values, label) in enumerate(
                [(pct_plants, "plants"), (pct_capacity, "capacity")], start=1):
            fig.add_trace(go.Bar(
                y=config.FUEL_ORDER, x=values, orientation="h", marker_color=colours,
                showlegend=False,
                hovertemplate="%{y}: %{x:.1f}% of " + label + "<extra></extra>",
            ), row=1, col=col)
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(ticksuffix="%", gridcolor="#eee")
        fig.update_layout(margin=dict(l=70, r=10, t=30, b=30), bargap=0.3,
                          plot_bgcolor="white")
        return fig
