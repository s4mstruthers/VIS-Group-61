"""
Geographic overview of all power plants.

Encoding (starting point, to be justified in the report):
  * mark     : point (one per plant)
  * position : latitude / longitude on a web-map projection (spatial attribute)
  * colour   : fuel group (categorical -> hue, fixed mapping in config.py)
  * size     : capacity (quantitative -> area, square-root scaled so area, not
               radius, grows with MW)
Interaction: zoom/pan to navigate; box/lasso select to brush plants, which
filters the linked views. A selection made in another view greys out
everything outside it here (linked highlighting).

Scaffold written with AI assistance (Claude) for Group 61.
"""

import numpy as np
import plotly.graph_objects as go
from dash import dcc, html

from .. import config


class PlantMap(html.Div):
    """Dash component holding the map; `update()` rebuilds the figure."""

    def __init__(self, name: str, plants):
        self.html_id = name.lower().replace(" ", "-")
        self.plants = plants
        super().__init__(
            className="graph_card",
            children=[html.H6(name), dcc.Graph(id=self.html_id, style={"height": "460px"})],
        )

    @staticmethod
    def _marker_size(capacity_mw):
        """Area-proportional marker size: diameter ~ sqrt(capacity)."""
        return np.clip(np.sqrt(capacity_mw) / 4, 2, 30)

    def update(self, visible_mask, highlight_mask=None):
        """
        visible_mask   : boolean Series - plants that pass the global filters.
        highlight_mask : boolean Series or None - plants selected in a linked view;
                         everything visible but not highlighted is drawn grey.
        """
        fig = go.Figure()
        data = self.plants[visible_mask]
        if highlight_mask is not None:
            # Grey context layer first so highlighted plants are drawn on top.
            context = data[~highlight_mask[visible_mask]]
            fig.add_trace(go.Scattermap(
                lat=context["latitude"], lon=context["longitude"], mode="markers",
                marker=dict(size=self._marker_size(context["capacity_mw"]),
                            color=config.MUTED_GREY, opacity=0.5),
                name="Not selected", hoverinfo="skip",
                customdata=context.index,
            ))
            data = data[highlight_mask[visible_mask]]

        # One trace per fuel group so the legend doubles as a fuel filter.
        for fuel in config.FUEL_ORDER:
            sub = data[data["fuel_group"] == fuel]
            if sub.empty:
                continue
            # customdata[0] is the row index, which lets callbacks recover the
            # selected plants; the other columns feed the hover tooltip.
            year_text = (sub["commissioning_year"].round().astype("Int64")
                         .astype(str).replace("<NA>", "unknown"))
            fig.add_trace(go.Scattermap(
                lat=sub["latitude"], lon=sub["longitude"], mode="markers",
                marker=dict(size=self._marker_size(sub["capacity_mw"]),
                            color=config.FUEL_COLOURS[fuel], opacity=0.75),
                name=fuel,
                text=sub["name"],
                customdata=np.column_stack([
                    sub.index, sub["capacity_mw"], year_text,
                    sub["confidence_2017"].astype(str),
                ]),
                hovertemplate=(
                    "<b>%{text}</b><br>" + fuel + " · %{customdata[1]:,.0f} MW"
                    "<br>Commissioned: %{customdata[2]}"
                    "<br>2017 generation: %{customdata[3]}<extra></extra>"
                ),
            ))

        fig.update_layout(
            map=dict(style=config.MAP_STYLE, zoom=0.8, center=dict(lat=25, lon=10)),
            margin=dict(l=0, r=0, t=0, b=0),
            legend=dict(orientation="h", y=0.02, x=0.01, bgcolor="rgba(255,255,255,0.8)",
                        itemsizing="constant"),
            dragmode="lasso",
            uirevision="keep-zoom",   # keep the user's zoom when the figure is rebuilt
        )
        return fig
