"""
Loading and preprocessing of the Global Power Plant Database (WRI, v1.3.0).

Produces two tables:
  * plants    - one row per power plant (34,936 rows), raw attributes plus
                derived attributes (fuel group, age, capacity factor, confidence).
  * countries - one row per country (167 rows), aggregated derived attributes
                (fuel shares, fleet age, diversity, capacity per person).

Scaffold written with AI assistance (Claude) for Group 61. The derived
attributes are documented in the report's data-abstraction section; keep the
two in sync when you change anything here.
"""

from functools import lru_cache

import numpy as np
import pandas as pd

from . import config

GEN_YEARS = list(range(2013, 2020))   # years with reported generation columns
EST_YEARS = list(range(2013, 2018))   # years with estimated generation columns


# --------------------------------------------------------------------------- #
# Plant-level table
# --------------------------------------------------------------------------- #
def _confidence_2017(row_reported: bool, note: str) -> str:
    """Map the 2017 generation provenance onto an ordinal confidence class."""
    if row_reported:
        return "Reported"
    if note in {"SOLAR-V1", "SOLAR-V1-NO-AGE", "WIND-V1", "HYDRO-V1"}:
        return "Fuel-specific model"
    if note == "CAPACITY-FACTOR-V1":
        return "Capacity-factor baseline"
    return "No estimate"


@lru_cache(maxsize=1)
def load_plants() -> pd.DataFrame:
    """Read the raw CSV once (cached) and add derived plant-level attributes."""
    df = pd.read_csv(config.RAW_CSV, low_memory=False)

    # --- Categorical groupings -------------------------------------------- #
    df["fuel_group"] = pd.Categorical(
        df["primary_fuel"].map(config.FUEL_GROUP),
        categories=config.FUEL_ORDER,
        ordered=False,
    )
    df["fuel_class"] = df["primary_fuel"].map(config.FUEL_CLASS)

    # --- Temporal: age (missing for ~50 % of plants; kept as NaN on purpose) #
    df["has_year"] = df["commissioning_year"].notna()
    df["age"] = config.REFERENCE_YEAR - df["commissioning_year"]
    df["commissioning_decade"] = (df["commissioning_year"] // 10 * 10).astype("Int64")

    # --- Capacity factor = actual generation / maximum possible generation - #
    # capacity_mw * 8760 h = MWh per year; divide by 1000 for GWh.
    potential_gwh = df["capacity_mw"] * config.HOURS_PER_YEAR / 1000
    for year in GEN_YEARS:
        df[f"cf_{year}"] = df[f"generation_gwh_{year}"] / potential_gwh
    # Negative generation exists (pumped storage, standby plants that consume
    # more than they produce). Flag it rather than silently dropping it.
    gen_cols = [f"generation_gwh_{y}" for y in GEN_YEARS]
    df["has_negative_generation"] = (df[gen_cols] < 0).any(axis=1)
    df["has_reported_generation"] = df[gen_cols].notna().any(axis=1)

    # --- Best available 2017 generation + how much to trust it ------------- #
    reported_2017 = df["generation_gwh_2017"].notna()
    df["generation_best_2017"] = df["generation_gwh_2017"].where(
        reported_2017, df["estimated_generation_gwh_2017"]
    )
    df["confidence_2017"] = [
        _confidence_2017(r, n)
        for r, n in zip(reported_2017, df["estimated_generation_note_2017"])
    ]
    df["confidence_2017"] = pd.Categorical(
        df["confidence_2017"], categories=config.CONFIDENCE_ORDER, ordered=True
    )

    # --- Log capacity, useful for size/position encodings (range 1-22,500 MW) #
    df["log10_capacity"] = np.log10(df["capacity_mw"])
    return df


# --------------------------------------------------------------------------- #
# Country-level table
# --------------------------------------------------------------------------- #
def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    """Median of `values` where each value counts with its weight (capacity)."""
    if len(values) == 0:
        return np.nan
    order = np.argsort(values)
    values, weights = values[order], weights[order]
    cumulative = np.cumsum(weights)
    return float(values[np.searchsorted(cumulative, cumulative[-1] / 2)])


def _summarise_country(group: pd.DataFrame) -> pd.Series:
    """Aggregate one country's plants into derived attributes."""
    capacity = group["capacity_mw"].sum()
    fuel_share = group.groupby("primary_fuel")["capacity_mw"].sum() / capacity
    class_share = group.groupby("fuel_class")["capacity_mw"].sum() / capacity
    dated_fossil = group[(group["fuel_class"] == "Fossil") & group["has_year"]]
    return pd.Series({
        "country_long": group["country_long"].iloc[0],
        "plants": len(group),
        "capacity_gw": capacity / 1000,
        "fossil_share": class_share.get("Fossil", 0.0),
        "renewable_share": class_share.get("Renewable", 0.0),
        "nuclear_share": class_share.get("Nuclear", 0.0),
        "coal_share": fuel_share.get("Coal", 0.0),
        # Herfindahl-Hirschman index of the fuel mix: 1 = a single fuel.
        "fuel_hhi": float((fuel_share ** 2).sum()),
        # Capacity-weighted median commissioning year of dated fossil plants.
        "fossil_median_year": _weighted_median(
            dated_fossil["commissioning_year"].to_numpy(),
            dated_fossil["capacity_mw"].to_numpy(),
        ),
        "share_capacity_dated": group.loc[group["has_year"], "capacity_mw"].sum() / capacity,
        "share_capacity_reported": group.loc[group["has_reported_generation"], "capacity_mw"].sum() / capacity,
    })


@lru_cache(maxsize=1)
def load_countries() -> pd.DataFrame:
    """Country-level derived table, joined with Natural Earth population."""
    plants = load_plants()
    countries = plants.groupby("country").apply(_summarise_country)
    population = pd.read_csv(config.POPULATION_CSV).set_index("iso_a3")
    countries = countries.join(population[["continent", "pop_est"]])
    countries["kw_per_person"] = countries["capacity_gw"] * 1e6 / countries["pop_est"]
    return countries


if __name__ == "__main__":
    # Quick self-check: `python -m vis_tool.data`
    p = load_plants()
    c = load_countries()
    print(f"{len(p):,} plants, {p['country'].nunique()} countries, "
          f"{p['capacity_mw'].sum() / 1e3:,.0f} GW")
    print(p["confidence_2017"].value_counts())
    config.PROCESSED_DIR.mkdir(exist_ok=True)
    c.to_csv(config.PROCESSED_DIR / "countries_derived.csv")
    print("wrote", config.PROCESSED_DIR / "countries_derived.csv")
