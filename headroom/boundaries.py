"""
Country outlines for view 5, from Natural Earth 1:50m admin-0 countries
(public domain, v5.1.2). 1:110m is too coarse at country scale.

The slimmed file (code + geometry only, coordinates rounded to 0.001 degree)
is committed, so the app runs offline. To rebuild it:

    python -m headroom.boundaries

AI-assisted (Claude) for Group 61.
"""

import json
import urllib.request
from functools import lru_cache

from vis_tool import config as base_config

SOURCE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
              "v5.1.2/geojson/ne_50m_admin_0_countries.geojson")
OUT = base_config.REPO_ROOT / "data" / "external" / "naturalearth_50m" / "countries_50m.geojson"


def _code(props: dict) -> str:
    # ISO_A3 is "-99" for Norway, France and a few others; ISO_A3_EH fills
    # those in. Kosovo has neither, so fall back to ADM0_A3 (KOS, as in GPPD).
    for key in ("ISO_A3_EH", "ISO_A3", "ADM0_A3"):
        value = props.get(key)
        if value and value != "-99":
            return value
    return props["ADM0_A3"]


def _round(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 3), round(coords[1], 3)]
    return [_round(c) for c in coords]


def prepare() -> None:
    with urllib.request.urlopen(SOURCE_URL) as response:
        raw = json.load(response)
    features = [{
        "type": "Feature",
        "properties": {"iso_a3": _code(f["properties"]), "name": f["properties"]["NAME"]},
        "geometry": {"type": f["geometry"]["type"], "coordinates": _round(f["geometry"]["coordinates"])},
    } for f in raw["features"]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":")))
    print(f"wrote {len(features)} countries to {OUT}")


@lru_cache(maxsize=1)
def _by_code() -> dict:
    if not OUT.exists():
        return {}
    data = json.loads(OUT.read_text())
    return {f["properties"]["iso_a3"]: f["geometry"] for f in data["features"]}


def rings(iso: str) -> list:
    """Outer and inner rings of a country as lists of (lon, lat); [] if unknown."""
    geom = _by_code().get(iso)
    if geom is None:
        return []
    polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [ring for polygon in polygons for ring in polygon]


if __name__ == "__main__":
    prepare()
