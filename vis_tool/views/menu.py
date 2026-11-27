"""
Left-hand control panel: description and global filters.

Scaffold written with AI assistance (Claude) for Group 61.
"""

from dash import dcc, html

from .. import config


def generate_description_card():
    """Title and one-line purpose of the tool."""
    return html.Div(
        id="description-card",
        children=[
            html.H5("Power Plant Explorer (working title)"),
            html.Div(
                id="intro",
                children=("Explore the world's power plants: where they are, how old "
                          "they are, and how much the numbers can be trusted."),
            ),
        ],
    )


def generate_control_card():
    """Global filters applied to every view."""
    return html.Div(
        id="control-card",
        children=[
            html.Label("Fuel class"),
            dcc.Checklist(
                id="filter-fuel-class",
                options=["Fossil", "Nuclear", "Renewable", "Other"],
                value=["Fossil", "Nuclear", "Renewable", "Other"],
                inline=True,
            ),
            html.Br(),
            html.Label("Minimum capacity (MW, log scale)"),
            dcc.Slider(
                id="filter-min-capacity",
                min=0, max=3, step=0.5, value=0,
                marks={0: "1", 1: "10", 2: "100", 3: "1000"},
            ),
            html.Br(),
            html.Label("2017 generation data confidence"),
            dcc.Checklist(
                id="filter-confidence",
                options=config.CONFIDENCE_ORDER,
                value=config.CONFIDENCE_ORDER,
            ),
            html.Br(),
            html.Button("Clear selections", id="clear-selection", n_clicks=0),
        ],
    )


def make_menu_layout():
    return [generate_description_card(), generate_control_card()]
