"""
Look for non-trivial patterns: concentration, structured missingness, fleet age,
capacity factors, and how well estimated generation matches reported generation.

Exploratory analysis script (AI-assisted, Claude) used to build the project plan.
Run from the repository root:  python analysis/02_explore_patterns.py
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

FOSSIL = {"Coal", "Gas", "Oil", "Petcoke", "Cogeneration"}
RENEW = {"Solar", "Wind", "Hydro", "Geothermal", "Biomass", "Wave and Tidal"}

# --- 1. Concentration: share of capacity held by the largest plants
s = df.capacity_mw.sort_values(ascending=False).reset_index(drop=True)
tot = s.sum()
for p in [0.01, 0.05, 0.10]:
    k = int(len(s) * p)
    print(f"top {p:.0%} plants ({k}) hold {s[:k].sum()/tot:.1%} of capacity")
print("plants < 10 MW:", (s < 10).mean().round(3), "of plants hold", (s[s < 10].sum() / tot).round(4), "of capacity")
share = df.groupby("primary_fuel").agg(n=("capacity_mw", "size"), cap=("capacity_mw", "sum"))
share["pct_plants"] = (share.n / share.n.sum() * 100).round(1)
share["pct_cap"] = (share.cap / share.cap.sum() * 100).round(1)
print(share.sort_values("pct_cap", ascending=False))

# --- 2. Missingness structure of commissioning year
df["has_year"] = df.commissioning_year.notna()
print("\nyear coverage by fuel (% plants / % capacity):")
g = df.groupby("primary_fuel").apply(lambda x: pd.Series({
    "pct_plants": x.has_year.mean() * 100,
    "pct_cap": x.loc[x.has_year, "capacity_mw"].sum() / x.capacity_mw.sum() * 100}))
print(g.round(1).sort_values("pct_cap"))
cy = df.groupby("country_long").apply(lambda x: pd.Series({
    "cap_gw": x.capacity_mw.sum() / 1000,
    "year_cov_cap": x.loc[x.has_year, "capacity_mw"].sum() / x.capacity_mw.sum() * 100,
    "owner_cov": x.owner.notna().mean() * 100,
    "gen_reported_cap": x.loc[x.generation_gwh_2017.notna() | x.generation_gwh_2019.notna(), "capacity_mw"].sum() / x.capacity_mw.sum() * 100}))
print("\ncoverage for top-15 countries by capacity:")
print(cy.sort_values("cap_gw", ascending=False).head(15).round(1))
print("countries with any reported generation:", (cy.gen_reported_cap > 0).sum(), "of", len(cy))
print("share of global capacity with reported gen (2017 or 2019):",
      round(df.loc[df.generation_gwh_2017.notna() | df.generation_gwh_2019.notna(), "capacity_mw"].sum() / tot * 100, 1))

# --- 3. Fleet age: coal median commissioning year by country (capacity-weighted where known)
def wmedian(v, w):
    o = np.argsort(v); v, w = np.asarray(v)[o], np.asarray(w)[o]
    c = np.cumsum(w); return v[np.searchsorted(c, c[-1] / 2)]
coal = df[(df.primary_fuel == "Coal") & df.has_year]
ca = coal.groupby("country_long").apply(lambda x: pd.Series({
    "coal_gw_dated": x.capacity_mw.sum() / 1000,
    "wmed_year": wmedian(x.commissioning_year.values, x.capacity_mw.values)}))
ca = ca[ca.coal_gw_dated > 5].sort_values("wmed_year")
print("\ncoal fleet capacity-weighted median commissioning year (countries > 5 GW dated coal):")
print(ca.round(1))

# --- 4. Capacity added per decade by fuel (dated plants only)
df["decade"] = (df.commissioning_year // 10 * 10)
pv = df[df.has_year].pivot_table(index="decade", columns="primary_fuel", values="capacity_mw", aggfunc="sum").fillna(0) / 1000
print("\nGW commissioned per decade (dated plants):")
print(pv[["Coal", "Gas", "Hydro", "Nuclear", "Oil", "Solar", "Wind"]].loc[1950:].round(0))

# --- 5. Capacity factor: reported generation / (capacity * 8.76)
for y in [2013, 2016, 2019]:
    cf = df[f"generation_gwh_{y}"] / (df.capacity_mw * 8.76)
    df[f"cf_{y}"] = cf
print("\nreported CF median by fuel (2013 vs 2019):")
cfm = df.groupby("primary_fuel")[["cf_2013", "cf_2019"]].median().round(3)
cfn = df.groupby("primary_fuel")[["cf_2019"]].count().rename(columns={"cf_2019": "n2019"})
print(cfm.join(cfn).sort_values("n2019", ascending=False))
print("plants with CF>1 in 2019:", (df.cf_2019 > 1).sum(), " negative gen 2019 by fuel:",
      df.loc[df.generation_gwh_2019 < 0, "primary_fuel"].value_counts().to_dict())

# --- 6. US coal: same plants 2013 vs 2019 (balanced panel)
us = df[(df.country == "USA") & (df.primary_fuel == "Coal") & df.generation_gwh_2013.notna() & df.generation_gwh_2019.notna()]
print("\nUS coal balanced panel n=", len(us), "gen 2013 TWh", round(us.generation_gwh_2013.sum() / 1000), "2019 TWh", round(us.generation_gwh_2019.sum() / 1000),
      "median CF 2013", round(us.cf_2013.median(), 3), "2019", round(us.cf_2019.median(), 3))
usg = df[(df.country == "USA") & (df.primary_fuel == "Gas") & df.generation_gwh_2013.notna() & df.generation_gwh_2019.notna()]
print("US gas balanced panel n=", len(usg), "gen 2013 TWh", round(usg.generation_gwh_2013.sum() / 1000), "2019 TWh", round(usg.generation_gwh_2019.sum() / 1000),
      "median CF 2013", round(usg.cf_2013.median(), 3), "2019", round(usg.cf_2019.median(), 3))
for f in ["Coal", "Gas", "Nuclear", "Wind", "Solar", "Hydro"]:
    sub = df[(df.country == "USA") & (df.primary_fuel == f)]
    print(f, "US reported TWh by year:", [round(sub[f"generation_gwh_{y}"].sum() / 1000) for y in range(2013, 2020)])

# --- 7. Reported vs estimated 2017 where both exist
both = df[df.generation_gwh_2017.notna() & df.estimated_generation_gwh_2017.notna() & (df.generation_gwh_2017 > 0)]
both = both.assign(ratio=both.estimated_generation_gwh_2017 / both.generation_gwh_2017,
                   ape=(both.estimated_generation_gwh_2017 - both.generation_gwh_2017).abs() / both.generation_gwh_2017)
print("\nestimated/reported 2017 by fuel (median ratio, median APE, n):")
print(both.groupby("primary_fuel").agg(n=("ratio", "size"), med_ratio=("ratio", "median"), med_ape=("ape", "median")).round(2).sort_values("n", ascending=False))
