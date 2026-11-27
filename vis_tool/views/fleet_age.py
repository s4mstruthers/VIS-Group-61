"""
Fleet-age profile: how much capacity was commissioned when, fossil vs renewable.

Encoding (starting point, to be justified in the report):
  * mark     : bar (line mark with length)
  * y        : commissioning year in 5-year bins (ordered -> position)
  * x        : capacity in GW (quantitative -> length on a common scale);
               fossil drawn to the left of zero, renewables to the right, like a
               population pyramid, so the two fleets' age structures can be compared
  * colour   : fuel group (same fixed mapping as every other view)
Plants without a commissioning year cannot be placed on the y axis; their
capacity is reported in the title instead of being silently dropped.
Interaction: box-select bars to brush a range of years; the map highlights
plants commissioned in that range.

Scaffold written with AI assistance (Claude) for Group 61.
"""

import plotly.graph_objects as go
from dash import dcc, html

from .. import config

BIN_YEARS = 5
LEFT_CLASSES = {"Fossil"}               # drawn to the left of the axis
RIGHT_CLASSES = {"Renewable"}           # drawn to the right


class FleetAge(html.Div):
    def __init__(self, name: str, plants):
        self.html_id = name.lower().replace(" ", "-")
        self.plants = plants
        super().__init__(
            className="graph_card",
            children=[html.H6(name), dcc.Graph(id=self.html_id, style={"height": "380px"})],
        )

    def update(self, mask):
        data = self.plants[mask]
        dated = data[data["has_year"] & (data["commissioning_year"] >= 1900)].copy()
        dated["bin"] = (dated["commissioning_year"] // BIN_YEARS * BIN_YEARS).astype(int)
        undated_gw = data.loc[~data["has_year"], "capacity_mw"].sum() / 1000
        total_gw = data["capacity_mw"].sum() / 1000

        # Which side of the axis each plant goes to: -1 fossil, +1 renewable,
        # 0 for nuclear/other (not part of this comparison).
        dated["side"] = dated["fuel_class"].map(
            lambda c: -1 if c in LEFT_CLASSES else (1 if c in RIGHT_CLASSES else 0)
        )
        dated = dated[dated["side"] != 0]

        fig = go.Figure()
        for fuel in config.FUEL_ORDER:
            # "Other" holds both fossil (petcoke) and renewable (biomass) plants,
            # so draw one trace per side and share a single legend entry.
            for i, (side, sub) in enumerate(dated[dated["fuel_group"] == fuel].groupby("side")):
                gw = sub.groupby("bin")["capacity_mw"].sum() / 1000
                labels = [f"{b}–{b + BIN_YEARS - 1}" for b in gw.index]
                fig.add_trace(go.Bar(
                    y=gw.index, x=side * gw.values, orientation="h", name=fuel,
                    legendgroup=fuel, showlegend=(i == 0),
                    marker_color=config.FUEL_COLOURS[fuel],
                    customdata=list(zip(gw.values, labels)),
                    hovertemplate=fuel + " %{customdata[1]}: %{customdata[0]:,.1f} GW<extra></extra>",
                ))

        fig.update_layout(
            barmode="relative",          # stack within each side of the axis
            bargap=0.15,
            title=dict(
                text=(f"Fossil ← | → Renewable · {undated_gw:,.0f} of {total_gw:,.0f} GW "
                      "has no commissioning year"),
                font=dict(size=12),
            ),
            xaxis=dict(title="Capacity commissioned (GW)", zeroline=True,
                       zerolinecolor="#888"),
            yaxis=dict(title="Commissioning year", dtick=10),
            margin=dict(l=50, r=10, t=40, b=40),
            legend=dict(orientation="h", y=-0.2),
            dragmode="select",
            plot_bgcolor="white",
        )
        # Symmetric x range with absolute tick labels on both sides of zero.
        side_totals = dated.groupby(["side", "bin"])["capacity_mw"].sum() / 1000
        extent = float(side_totals.max()) if not side_totals.empty else 1.0
        step = _nice_step(extent)
        ticks = [i * step for i in range(-int(extent // step) - 1, int(extent // step) + 2)]
        fig.update_xaxes(range=[-extent * 1.05, extent * 1.05], tickvals=ticks,
                         ticktext=[f"{abs(t):,.0f}" for t in ticks],
                         showgrid=True, gridcolor="#eee")
        return fig


def _nice_step(extent: float) -> float:
    """Pick a round tick step (1, 2 or 5 x 10^k) giving roughly 3 ticks per side."""
    raw = extent / 3
    magnitude = 10 ** int(f"{raw:e}".split("e")[1])
    for factor in (1, 2, 5, 10):
        if raw <= factor * magnitude:
            return factor * magnitude
    return 10 * magnitude
