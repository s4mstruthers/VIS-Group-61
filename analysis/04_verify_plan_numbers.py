"""
Re-compute every number quoted in the project plan PDF so it can be checked.

Exploratory analysis script (AI-assisted, Claude) used to build the project plan.
Run from the repository root:  python analysis/04_verify_plan_numbers.py
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CSV = sys.argv[1] if len(sys.argv) > 1 else REPO / "data" / "raw" / "global_power_plant_database.csv"
import pandas as pd
df = pd.read_csv(CSV, low_memory=False)
coal = df[df.primary_fuel == "Coal"]
d = coal[coal.commissioning_year.notna()]
print("dated coal GW", round(d.capacity_mw.sum()/1000), "of which >=2000:", round(d.loc[d.commissioning_year >= 2000, "capacity_mw"].sum() / d.capacity_mw.sum(), 3))
for c in ["QAT", "KWT", "BHR", "PRY", "NOR"]:
    x = df[df.country == c]
    print(c, (x.groupby("primary_fuel").capacity_mw.sum() / x.capacity_mw.sum()).round(2).to_dict())
gen_any = df[[f"generation_gwh_{y}" for y in range(2013, 2020)]].notna().any(axis=1)
print("plants with any reported gen:", gen_any.sum(), "of which USA:", (gen_any & (df.country == "USA")).sum(), "share", round((gen_any & (df.country == "USA")).sum() / gen_any.sum(), 3))
print("countries with any reported gen:", df.loc[gen_any, "country"].nunique())
cap_rep = df.loc[gen_any, "capacity_mw"].sum() / df.capacity_mw.sum()
print("capacity share with any reported gen:", round(cap_rep, 3))
cov = df.groupby("country").apply(lambda x: x.loc[x.commissioning_year.notna(), "capacity_mw"].sum() / x.capacity_mw.sum())
print("countries with <10% capacity dated:", (cov < 0.1).sum(), "of", len(cov))
print("CHN share of global capacity", round(df[df.country == "CHN"].capacity_mw.sum() / df.capacity_mw.sum(), 3))
print("USA share of plants", round((df.country == "USA").mean(), 3))
# negative generation explanation
neg = df[(df.generation_gwh_2019 < 0)]
print("neg 2019 n", len(neg), "countries", neg.country.value_counts().to_dict())
# balanced panel US CF by year (coal, gas) using plants reporting all 7 years
cols = [f"generation_gwh_{y}" for y in range(2013, 2020)]
for f in ["Coal", "Gas"]:
    p = df[(df.country == "USA") & (df.primary_fuel == f)].dropna(subset=cols)
    print(f, "panel n", len(p), "TWh", [round(p[c].sum()/1000) for c in cols], "median CF", [round((p[c] / (p.capacity_mw * 8.76)).median(), 3) for c in cols])
# largest plant
print(df.nlargest(3, "capacity_mw")[["name", "country_long", "primary_fuel", "capacity_mw"]])
print("pumped storage named hydro w/ negative gen:", neg[neg.primary_fuel == "Hydro"].name.head(5).tolist())
