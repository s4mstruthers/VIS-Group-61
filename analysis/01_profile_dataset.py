"""
Profile the dataset: shape, attribute types, missingness and key distributions.

Exploratory analysis script (AI-assisted, Claude) used to build the project plan.
Run from the repository root:  python analysis/01_profile_dataset.py
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CSV = sys.argv[1] if len(sys.argv) > 1 else REPO / "data" / "raw" / "global_power_plant_database.csv"
import pandas as pd
import numpy as np

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)

df = pd.read_csv(CSV, low_memory=False)
print("shape", df.shape)
print("\n--- dtypes & missing % ---")
miss = (df.isna().mean() * 100).round(1)
print(pd.DataFrame({"dtype": df.dtypes.astype(str), "missing_%": miss, "n_unique": df.nunique()}))

print("\n--- countries", df.country.nunique(), "| fuels", df.primary_fuel.nunique())
print(df.primary_fuel.value_counts())
print("\n--- capacity by fuel (GW) ---")
cap = df.groupby("primary_fuel").capacity_mw.agg(["count", "sum", "median", "mean", "max"])
cap["sum"] = cap["sum"] / 1000
print(cap.sort_values("sum", ascending=False).round(1))
print("total GW", round(df.capacity_mw.sum() / 1000, 1))
print("\n--- capacity describe ---")
print(df.capacity_mw.describe(percentiles=[.1, .25, .5, .75, .9, .99]))
print("\n--- commissioning_year ---")
print(df.commissioning_year.describe())
print("\n--- year_of_capacity_data ---")
print(df.year_of_capacity_data.value_counts(dropna=False).head(10))
print("\n--- other fuel ---")
print(df.other_fuel1.value_counts().head(10))
print("\n--- owner top ---")
print(df.owner.value_counts().head(15))
print("\n--- source top ---")
print(df.source.value_counts().head(15))
print("\n--- generation_data_source ---")
print(df.generation_data_source.value_counts().head(10))
for y in range(2013, 2020):
    c = f"generation_gwh_{y}"
    print(y, "reported n=", df[c].notna().sum(), "negative n=", (df[c] < 0).sum())
for y in range(2013, 2018):
    c = f"estimated_generation_gwh_{y}"
    print(y, "estimated n=", df[c].notna().sum(), df[f"estimated_generation_note_{y}"].value_counts().to_dict())
print("\n--- top countries by capacity GW ---")
print((df.groupby("country_long").capacity_mw.sum() / 1000).sort_values(ascending=False).head(15).round(1))
print("\n--- top countries by plant count ---")
print(df.country_long.value_counts().head(10))
