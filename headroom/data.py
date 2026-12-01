"""
Data for the Headroom prototype, built on the repo's existing loader.

Tables:
  * countries()     one row per country: renewable share, GW, kW per person,
                    source diversity, reported share (view 2), and per-source
                    capacity and generation (view 4).
  * world()         world references (medians, reported share).
  * plant_output()  plant-level capacity factor and its year-to-year variation
                    for renewable plants with enough reported years (view 3).
  * hexbin()        a country's plants binned into fixed-size hexagons (view 5).

AI-assisted (Claude) for Group 61. Every derived attribute here belongs in the
report's data abstraction; keep the two in sync.
"""

from functools import lru_cache

import numpy as np
import pandas as pd

from vis_tool import config as base_config
from vis_tool.data import load_plants

from . import config


# --------------------------------------------------------------------------- #
# Plants
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=1)
def plants() -> pd.DataFrame:
    df = load_plants().copy()
    df["renewable"] = df["primary_fuel"].isin(config.SOURCES)
    df["reported_gen"] = df[f"generation_gwh_{config.GEN_YEAR}"].notna()
    df["best_gen"] = df["generation_best_2017"]
    return df


# --------------------------------------------------------------------------- #
# Countries
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=1)
def countries() -> pd.DataFrame:
    p = plants()
    ne = pd.read_csv(base_config.POPULATION_CSV).set_index("iso_a3")

    total = p.groupby("country")["capacity_mw"].sum()
    ren = p[p["renewable"]]
    c = pd.DataFrame({
        "name": p.groupby("country")["country_long"].first(),
        "capacity_gw": total / 1000,
        "ren_gw": ren.groupby("country")["capacity_mw"].sum().reindex(total.index).fillna(0) / 1000,
        "plants": p.groupby("country").size(),
    })

    # Per source: capacity (GW), best-available generation (TWh) and whether
    # enough of that capacity reports generation to call it "reported".
    for s in config.SOURCES:
        sp = p[p["primary_fuel"] == s]
        cap = sp.groupby("country")["capacity_mw"].sum()
        cap_rep = sp[sp["reported_gen"]].groupby("country")["capacity_mw"].sum()
        c[f"cap_{s}"] = cap.reindex(c.index).fillna(0) / 1000
        c[f"gen_{s}"] = sp.groupby("country")["best_gen"].sum(min_count=1).reindex(c.index) / 1000
        c[f"rep_{s}"] = (cap_rep.reindex(c.index).fillna(0)
                         / cap.reindex(c.index)).fillna(0) >= config.REPORTED_THRESHOLD

    c["ren_share"] = c["ren_gw"] / c["capacity_gw"]
    shares = c[[f"cap_{s}" for s in config.SOURCES]].div(c["ren_gw"].replace(0, np.nan), axis=0)
    # Diversity of the renewable mix: 1 - Herfindahl, scaled so 1 = an even
    # split over all five sources and 0 = a single source.
    c["diversity"] = ((1 - (shares ** 2).sum(axis=1)) / (1 - 1 / len(config.SOURCES))).where(c["ren_gw"] > 0)

    # Share of renewable capacity whose plants report generation in any year
    # 2013-2019 (view 2, T5). The rest of the output is modelled by WRI.
    gen_cols = [f"generation_gwh_{y}" for y in config.GEN_YEARS]
    rep_any = ren[ren[gen_cols].notna().any(axis=1)]
    c["ren_reported_gw"] = rep_any.groupby("country")["capacity_mw"].sum().reindex(c.index).fillna(0) / 1000
    c["reported_share"] = (c["ren_reported_gw"] / c["ren_gw"]).where(c["ren_gw"] > 0)

    # Natural Earth population (GDP is deliberately not used: see mock-up v5).
    c = c.join(ne[["pop_est"]], how="inner")
    c["kw_pp"] = c["ren_gw"] * 1e6 / c["pop_est"]
    return c


@lru_cache(maxsize=1)
def screened() -> pd.DataFrame:
    """Countries with any renewable plant: the population views 1 and 2 screen."""
    c = countries()
    return c[c["ren_gw"] > 0]


@lru_cache(maxsize=1)
def world() -> dict:
    """World references: medians for the bullet ticks, reported share for view 2."""
    c = screened()
    return {
        "median_share": float(countries()["ren_share"].median()),
        "median_kw_pp": float(c["kw_pp"].median()),
        "reported_share": float(c["ren_reported_gw"].sum() / c["ren_gw"].sum()),
        "nothing_reported": int((c["reported_share"] == 0).sum()),
        "n": len(c),
    }


def no_renewables() -> list[str]:
    c = countries()
    return sorted(c.loc[c["ren_gw"] == 0, "name"].tolist())


# --------------------------------------------------------------------------- #
# View 3: plant output
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=1)
def plant_output() -> pd.DataFrame:
    """Renewable plants with >= MIN_REPORTED_YEARS plausible reported years.

    A year is plausible when its capacity factor lies in (0, 1]; negative or
    above-capacity values are data errors or storage behaviour.
    """
    p = plants()
    p = p[p["renewable"]]
    cf = p[[f"cf_{y}" for y in config.GEN_YEARS]]
    cf = cf.where((cf > 0) & (cf <= 1))
    n = cf.notna().sum(axis=1)
    keep = n >= config.MIN_REPORTED_YEARS
    out = pd.DataFrame({
        "country": p.loc[keep, "country"],
        "source": p.loc[keep, "primary_fuel"],
        "cf": cf[keep].mean(axis=1),
        # Year-to-year variation = coefficient of variation of the yearly CF.
        "variation": cf[keep].std(axis=1) / cf[keep].mean(axis=1),
    })
    return out


def quartiles(values: pd.Series) -> dict:
    q = values.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
    return {"lo": q[0.05], "q1": q[0.25], "med": q[0.5], "q3": q[0.75], "hi": q[0.95]}


# --------------------------------------------------------------------------- #
# View 5: hexagon binning
# --------------------------------------------------------------------------- #
def _hex_round(q, r):
    """Round fractional axial hex coordinates to the nearest hexagon."""
    x, z = q, r
    y = -x - z
    rx, ry, rz = np.round(x), np.round(y), np.round(z)
    dx, dy, dz = np.abs(rx - x), np.abs(ry - y), np.abs(rz - z)
    fix_x = (dx > dy) & (dx > dz)
    fix_z = ~fix_x & (dz >= dy)
    rx = np.where(fix_x, -ry - rz, rx)
    rz = np.where(fix_z, -rx - ry, rz)
    return rx.astype(int), rz.astype(int)


def wrap_lon(lon, lon0):
    """Shift longitudes to within 180 degrees of lon0, so countries that cross
    the antimeridian (US Aleutians, Russia, Fiji) stay in one piece."""
    return ((np.asarray(lon) - lon0 + 180) % 360) - 180 + lon0


def hexbin(iso: str, km: float):
    """Bin one country's plants into pointy-top hexagons `km` across (flat to flat).

    Positions use a local equirectangular projection in km, which is fine at
    country scale. Returns (cells, plants-with-cell-id, hex radius in km).
    """
    p = plants()
    p = p[p["country"] == iso].copy()
    if p.empty:
        return pd.DataFrame(), p, 0
    lat0 = np.deg2rad(p["latitude"].mean())
    p["lon_w"] = wrap_lon(p["longitude"], p["longitude"].median())
    p["x"] = p["lon_w"] * 111.32 * np.cos(lat0)
    p["y"] = p["latitude"] * 110.57
    size = km / np.sqrt(3)                     # centre-to-corner radius
    q = (np.sqrt(3) / 3 * p["x"] - p["y"] / 3) / size
    r = (2 / 3 * p["y"]) / size
    hq, hr = _hex_round(q.to_numpy(), r.to_numpy())
    p["cell"] = [f"{a}_{b}" for a, b in zip(hq, hr)]
    p["hq"], p["hr"] = hq, hr

    rows = []
    for cell, g in p.groupby("cell"):
        by_fuel = g.groupby("primary_fuel")["capacity_mw"].sum().sort_values(ascending=False)
        main = by_fuel.index[0]
        total = by_fuel.sum()
        cq, cr = g["hq"].iloc[0], g["hr"].iloc[0]
        rows.append({
            "cell": cell,
            "cx": size * np.sqrt(3) * (cq + cr / 2),
            "cy": size * 1.5 * cr,
            "mw": total,
            "plants": len(g),
            "main": main,
            "main_share": by_fuel.iloc[0] / total if total else 0,
        })
    return pd.DataFrame(rows), p, size
