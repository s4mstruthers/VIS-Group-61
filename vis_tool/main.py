"""Creates the Dash application object shared by app.py and the views."""

from dash import Dash

# `assets/` next to this file is picked up automatically (CSS from the course framework).
app = Dash(__name__, title="Power Plant Explorer")
