"""
Country-level derived attributes (fuel shares, diversity, fleet age, capacity per
person) and a few candidate insights (lock-in quadrant, solar latitude).

Exploratory analysis script (AI-assisted, Claude) used to build the project plan.
Run from the repository root:  python analysis/03_country_table.py
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CSV = sys.argv[1] if len(sys.argv) > 1 else REPO / "data" / "raw" / "global_power_plant_database.csv"
import pandas as pd
import numpy as np

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)
df = pd.read_csv(CSV, low_memory=False)
world = pd.read_csv(REPO / "data" / "external" / "naturalearth_population.csv")

FOSSIL = ["Coal", "Gas", "Oil", "Petcoke", "Cogeneration"]
RENEW = ["Solar", "Wind", "Hydro", "Geothermal", "Biomass", "Wave and Tidal"]

def wmedian(v, w):
    """Capacity-weighted median (returns NaN for empty input)."""
    if len(v) == 0:
        return np.nan
    o = np.argsort(v); v, w = np.asarray(v)[o], np.asarray(w)[o]
    c = np.cumsum(w); return v[np.searchsorted(c, c[-1] / 2)]

def summarise(x):
    cap = x.capacity_mw.sum()
    shares = x.groupby("primary_fuel").capacity_mw.sum() / cap
    fos = x[x.primary_fuel.isin(FOSSIL) & x.commissioning_year.notna()]
    return pd.Series({
        "plants": len(x), "cap_gw": cap / 1000,
        "renew_share": shares.reindex(RENEW).fillna(0).sum(),
        "fossil_share": shares.reindex(FOSSIL).fillna(0).sum(),
        "coal_share": shares.get("Coal", 0),
        "hhi": (shares ** 2).sum(),                        # Herfindahl index of fuel mix (1 = single fuel)
        "fossil_wmed_year": wmedian(fos.commissioning_year.values, fos.capacity_mw.values),
        "pct_cap_reported_gen": x.loc[x.generation_gwh_2017.notna() | x.generation_gwh_2019.notna(), "capacity_mw"].sum() / cap,
        "pct_cap_dated": x.loc[x.commissioning_year.notna(), "capacity_mw"].sum() / cap,
    })

c = df.groupby("country").apply(summarise)
names = df.groupby("country").country_long.first()
c = c.join(names)
pop = world.set_index("iso_a3")[["pop_est", "continent"]]
c = c.join(pop)
c["kw_per_cap"] = c.cap_gw * 1e6 / c.pop_est
print("countries matched to population:", c.pop_est.notna().sum(), "of", len(c))
print("\nkW per capita by continent (sum cap / sum pop over matched countries):")
m = c.dropna(subset=["pop_est"])
print((m.groupby("continent").cap_gw.sum() * 1e6 / m.groupby("continent").pop_est.sum()).round(3))
print("\nlowest kW/cap (pop > 10M):")
print(m[m.pop_est > 1e7].sort_values("kw_per_cap")[["country_long", "cap_gw", "plants", "kw_per_cap"]].head(10).round(3))
print("\nmost single-fuel dependent (cap > 5 GW):")
big = c[c.cap_gw > 5]
print(big.sort_values("hhi", ascending=False)[["country_long", "cap_gw", "hhi", "coal_share", "renew_share"]].head(10).round(2))
print("\nlock-in quadrant: fossil_share > 0.6 and fossil_wmed_year >= 2005 (cap > 10 GW):")
q = c[(c.cap_gw > 10) & (c.fossil_share > 0.6) & (c.fossil_wmed_year >= 2005)]
print(q[["country_long", "cap_gw", "fossil_share", "fossil_wmed_year", "pct_cap_dated"]].round(2))
print("\nold-fossil & high-renewable (cap > 10 GW, renew_share > 0.4):")
print(c[(c.cap_gw > 10) & (c.renew_share > 0.4)][["country_long", "cap_gw", "renew_share", "fossil_wmed_year"]].sort_values("renew_share", ascending=False).round(2))
c.to_csv(REPO / "data" / "processed" / "countries_exploration.csv")

# --- solar: latitude vs estimated capacity factor (2017 model) and where plants sit
sol = df[df.primary_fuel == "Solar"].copy()
sol["cf_est"] = sol.estimated_generation_gwh_2017 / (sol.capacity_mw * 8.76)
sol["lat_band"] = pd.cut(sol.latitude.abs(), [0, 15, 25, 35, 45, 55, 70])
print("\nsolar by |latitude| band: plants, GW, median estimated CF 2017")
print(sol.groupby("lat_band", observed=True).agg(n=("capacity_mw", "size"), gw=("capacity_mw", lambda v: v.sum() / 1000), cf=("cf_est", "median")).round(3))
print("solar plant count top countries:", sol.country_long.value_counts().head(6).to_dict())
print("share of solar plants above 45 deg |lat|:", round((sol.latitude.abs() > 45).mean(), 3))
uk = sol[sol.country == "GBR"]; es = sol[sol.country == "ESP"]
print("UK solar n", len(uk), "median est CF", round(uk.cf_est.median(), 3), "| Spain n", len(es), "median est CF", round(es.cf_est.median(), 3))
