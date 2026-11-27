"""
Global configuration: file paths, fuel groupings and the fixed colour mapping.

Scaffold written with AI assistance (Claude) for Group 61. Review and adapt it;
the colour and grouping choices below are starting points that the group must
justify in the report (see the colour lectures and the report's design section).
"""

from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths (resolved relative to the repository root so the app runs from anywhere)
# --------------------------------------------------------------------------- #
REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = REPO_ROOT / "data" / "raw" / "global_power_plant_database.csv"
POPULATION_CSV = REPO_ROOT / "data" / "external" / "naturalearth_population.csv"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"

# Reference year for plant age. The database (v1.3.0) was released in June 2021.
REFERENCE_YEAR = 2021

# Hours in a (non-leap) year, used to turn MW of capacity into GWh of potential output.
HOURS_PER_YEAR = 8760

# --------------------------------------------------------------------------- #
# Fuel groupings
# --------------------------------------------------------------------------- #
# The raw data has 15 primary fuels. Eight display groups keep the categorical
# colour count at a level people can still tell apart; the smallest fuels are
# folded into "Other" (they are < 1.5 % of global capacity together).
FUEL_GROUP = {
    "Coal": "Coal",
    "Gas": "Gas",
    "Hydro": "Hydro",
    "Nuclear": "Nuclear",
    "Oil": "Oil",
    "Wind": "Wind",
    "Solar": "Solar",
    "Biomass": "Other",
    "Waste": "Other",
    "Geothermal": "Other",
    "Storage": "Other",
    "Cogeneration": "Other",
    "Petcoke": "Other",
    "Wave and Tidal": "Other",
    "Other": "Other",
}

# Display order = global installed capacity, largest first. This order is also
# the stacking order in bar charts and the legend order everywhere.
FUEL_ORDER = ["Coal", "Gas", "Hydro", "Nuclear", "Oil", "Wind", "Solar", "Other"]

# Coarser classes used for derived country-level shares (renewable share etc.).
FUEL_CLASS = {
    "Coal": "Fossil", "Gas": "Fossil", "Oil": "Fossil", "Petcoke": "Fossil",
    "Cogeneration": "Fossil",
    "Nuclear": "Nuclear",
    "Hydro": "Renewable", "Wind": "Renewable", "Solar": "Renewable",
    "Geothermal": "Renewable", "Biomass": "Renewable", "Wave and Tidal": "Renewable",
    "Waste": "Other", "Storage": "Other", "Other": "Other",
}

# --------------------------------------------------------------------------- #
# Colour
# --------------------------------------------------------------------------- #
# Fixed fuel -> colour mapping ("colour follows the entity"): a fuel keeps its
# colour in every view and under every filter. The eight hues are a palette whose
# adjacent pairs were checked for colour-vision-deficiency separation in this
# order. Caveat for the report: on a map every pair can be adjacent, and eight
# hues are not all separable under CVD there, so the map should support the hue
# with filtering, a legend and tooltips (or colour by fuel class at overview).
FUEL_COLOURS = {
    "Coal": "#257de0",
    "Gas": "#f47230",
    "Hydro": "#00b894",
    "Nuclear": "#f2a600",
    "Oil": "#ee7fac",
    "Wind": "#008a17",
    "Solar": "#6a4ce2",
    "Other": "#ec4647",
}

# Base map. "carto-positron" is a light, low-contrast basemap so the plant
# marks stand out; it needs internet. Use "white-bg" to run fully offline.
MAP_STYLE = "carto-positron"

# Neutral used for de-emphasised (unselected) marks.
MUTED_GREY = "#d0d0d0"

# Ordinal labels for how trustworthy a plant's 2017 generation value is.
CONFIDENCE_ORDER = [
    "Reported",
    "Fuel-specific model",
    "Capacity-factor baseline",
    "No estimate",
]
