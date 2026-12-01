"""
Settings for the Headroom prototype (data-centre siting, mock-up v4).

AI-assisted (Claude) for Group 61. Review and adapt; every number here is a
design choice the report has to justify.
"""

# The five renewable sources the tool compares. Fossil, nuclear, storage and
# "other" are left out of the table and legends so grey keeps one meaning
# (magnitude). They still count in the denominator of "renewable share".
SOURCES = ["Hydro", "Wind", "Solar", "Geothermal", "Biomass"]

# One hue per source, the same in every view.
SOURCE_COLOURS = {
    "Hydro": "#1f5fae",
    "Wind": "#35a6c9",
    "Solar": "#e0a300",
    "Geothermal": "#d0583c",
    "Biomass": "#7b5532",
}
# Lighter tint of each hue for map cells where the main source holds < 80 %.
SOURCE_TINTS = {
    "Hydro": "#a9c4e6",
    "Wind": "#acdcea",
    "Solar": "#f2d98c",
    "Geothermal": "#ecb7a8",
    "Biomass": "#c9b29b",
}
INK = "#111111"          # shortlist rings, reported generation, axes
GREY = "#a8abb0"         # magnitude only (dots, diversity bars)
NON_RENEWABLE = "#9b9b9b"  # map cells whose main source is not renewable

# Starting state. The shortlist is what the user is deciding between; the
# comparators fill the table so the shortlist has context.
DEFAULT_SHORTLIST = ["NOR", "PRY"]
COMPARATORS = ["BRA", "CAN", "SWE", "CHN", "IND", "USA", "DEU"]
TABLE_ROWS = 9           # shortlist + comparators shown in view 4

# Year of generation shown in the table (the last year with model estimates).
GEN_YEAR = 2017
GEN_YEARS = list(range(2013, 2020))

# A source's generation counts as "reported" in view 4 when at least this share
# of its capacity in the country reports generation for GEN_YEAR.
REPORTED_THRESHOLD = 0.5

# View 3: plants need this many years of plausible reported generation.
MIN_REPORTED_YEARS = 3

# View 5: hexagon size (flat-to-flat, km) and the "clear main source" cut-off.
HEX_SIZES_KM = [25, 50, 100]
DEFAULT_HEX_KM = 50
DOMINANT_SHARE = 0.8

# View 2: how much of each source's world capacity the database holds.
# Source: Byers et al. (2021), WRI technical note "A Global Database of Power
# Plants", Table 2. Values copied from mock-up v5: check them against the
# note before the final report. External constants, not computed from the CSV.
DATABASE_COVERAGE = {
    "Geothermal": 0.90,
    "Hydro": 0.88,
    "Biomass": 0.76,
    "Wind": 0.39,
    "Solar": 0.30,
}
