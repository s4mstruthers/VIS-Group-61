"""
Render the charts used in the project-plan PDF (SVG + PDF) and dump the
numbers they show to JSON, so the plan's text can quote them exactly.

Exploratory analysis script (AI-assisted, Claude). Run from the repo root:
    python analysis/05_plan_figures.py
Extra dependencies (not needed for the app): geopandas, matplotlib.
Output: docs/figures/ (f1 ... f7 as .pdf and .svg, plan_numbers.json).
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

matplotlib.use("Agg")
REPO = Path(__file__).resolve().parent.parent
CSV = REPO / "data" / "raw" / "global_power_plant_database.csv"
SHP = REPO / "data" / "external" / "naturalearth_lowres" / "naturalearth_lowres.shp"
OUT = REPO / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- style --- #
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 9, "text.color": INK,
    "axes.labelcolor": INK2, "axes.edgecolor": GRID, "axes.linewidth": 0.8,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.spines.top": False, "axes.spines.right": False,
    "svg.fonttype": "none",  # keep text as text in the SVG (sharper, selectable)
    "pdf.fonttype": 42,      # embed TrueType, not Type 3, in PDFs (safer for LaTeX)
})
FUEL_ORDER = ["Coal", "Gas", "Hydro", "Nuclear", "Oil", "Wind", "Solar", "Other"]
FUEL_COLOURS = dict(zip(FUEL_ORDER, ["#257de0", "#f47230", "#00b894", "#f2a600",
                                      "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]))
BLUE, GREY = "#257de0", "#c9c9c9"
GROUP = {f: f for f in FUEL_ORDER[:-1]}

df = pd.read_csv(CSV, low_memory=False)
df["fuel_group"] = df.primary_fuel.map(lambda f: GROUP.get(f, "Other"))
nums = {}


def save(fig, name):
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", transparent=True, dpi=300)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", transparent=True, dpi=300)
    plt.close(fig)


# ------------------------------------------- 1. count vs capacity --------- #
cnt = df.fuel_group.value_counts(normalize=True).reindex(FUEL_ORDER) * 100
cap = df.groupby("fuel_group").capacity_mw.sum().reindex(FUEL_ORDER)
cap = cap / cap.sum() * 100
fig, ax = plt.subplots(figsize=(4.9, 1.45))
for row, series in enumerate([cap, cnt]):
    left = 0
    for f in FUEL_ORDER:
        w = series[f]
        ax.barh(row, w, left=left, height=0.62, color=FUEL_COLOURS[f], edgecolor="white", linewidth=1.2)
        if w >= 8:
            ax.text(left + w / 2, row, f"{f}\n{w:.0f}%", ha="center", va="center", fontsize=7,
                    color="white", fontweight="semibold", linespacing=0.95)
        left += w
ax.set_yticks([0, 1], ["Share of\ncapacity", "Share of\nplants"])
ax.set_xlim(0, 100); ax.set_xticks([])
ax.spines[["left", "bottom"]].set_visible(False); ax.tick_params(length=0)
ax.invert_yaxis()
handles = [plt.Rectangle((0, 0), 1, 1, color=FUEL_COLOURS[f]) for f in FUEL_ORDER]
ax.legend(handles, FUEL_ORDER, ncol=8, frameon=False, fontsize=6.5, loc="upper center",
          bbox_to_anchor=(0.5, -0.02), handlelength=0.8, columnspacing=0.8, handletextpad=0.3)
save(fig, "f1_count_vs_capacity")
s = df.capacity_mw.sort_values(ascending=False)
nums["f1"] = {"solar_plants": round(cnt["Solar"], 1), "solar_cap": round(cap["Solar"], 1),
              "coal_plants": round(cnt["Coal"], 1), "coal_cap": round(cap["Coal"], 1),
              "top1_share": round(s.iloc[: len(s) // 100].sum() / s.sum() * 100, 1),
              "lt10_plants": round((s < 10).mean() * 100, 0), "lt10_cap": round(s[s < 10].sum() / s.sum() * 100, 1)}

# ------------------------------------------- 2. coal fleet age ------------ #
def wmedian(v, w):
    o = np.argsort(v); v, w = v[o], w[o]; c = np.cumsum(w)
    return v[np.searchsorted(c, c[-1] / 2)]

coal = df[(df.primary_fuel == "Coal") & df.commissioning_year.notna()]
rows = []
for c, g in coal.groupby("country_long"):
    if g.capacity_mw.sum() > 5000:
        rows.append((c, g.capacity_mw.sum() / 1000, wmedian(g.commissioning_year.values, g.capacity_mw.values)))
ages = pd.DataFrame(rows, columns=["country", "gw", "year"]).sort_values("year")
ages["country"] = ages.country.replace({"United States of America": "United States", "Czech Republic": "Czechia"})
young = ages.year >= 2005
fig, ax = plt.subplots(figsize=(3.9, 2.35))
y = np.arange(len(ages))
ax.hlines(y, 1955, ages.year, color=GRID, lw=0.8)
ax.scatter(ages.year, y, s=np.clip(np.sqrt(ages.gw) * 9, 10, 280), c=np.where(young, BLUE, GREY),
           edgecolor="white", linewidth=1.0, zorder=3)
ax.set_yticks(y, ages.country, fontsize=6.3)
ax.set_xlim(1955, 2022); ax.set_xlabel("Capacity-weighted median commissioning year of coal fleet")
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.axvline(1981, color=INK2, lw=0.6)
ax.text(1981.5, len(ages) - 0.6, "40 years before 2021", fontsize=6.5, color=INK2, va="top")
for _, r in ages[ages.country.isin(["China", "India", "United States"])].iterrows():
    ax.annotate(f"{r.gw:,.0f} GW", (r.year, list(ages.country).index(r.country)), xytext=(-12, 0),
                textcoords="offset points", fontsize=6.5, color=INK2, ha="right", va="center")
save(fig, "f2_coal_age")
dc = coal.capacity_mw.sum()
nums["f2"] = {"since2000": round(coal.loc[coal.commissioning_year >= 2000, "capacity_mw"].sum() / dc * 100, 0),
              "years": {r.country: int(round(r.year)) for r in ages.itertuples()}}

# ------------------------------------------- 3. reported-generation map --- #
world = gpd.read_file(SHP)
world = world[world.name != "Antarctica"]
rep = df[[f"generation_gwh_{y}" for y in range(2013, 2020)]].notna().any(axis=1)
fig, ax = plt.subplots(figsize=(4.7, 2.2))
world.plot(ax=ax, color="#f2f2f2", edgecolor="white", linewidth=0.4)
ax.scatter(df.loc[~rep, "longitude"], df.loc[~rep, "latitude"], s=0.6, c="#b5b5b5", lw=0, label="Generation estimated or missing", rasterized=True)
ax.scatter(df.loc[rep, "longitude"], df.loc[rep, "latitude"], s=0.9, c=BLUE, lw=0, label="Generation reported (any year 2013–2019)", rasterized=True)
ax.set_xlim(-170, 180); ax.set_ylim(-57, 80); ax.set_axis_off()
leg = ax.legend(loc="lower left", frameon=False, fontsize=7, markerscale=7, handletextpad=0.2)
save(fig, "f3_reported_map")
nums["f3"] = {"plants_rep": int(rep.sum()), "us_share": round((rep & (df.country == "USA")).sum() / rep.sum() * 100, 0),
              "countries_rep": int(df.loc[rep, "country"].nunique()),
              "cap_rep": round(df.loc[rep, "capacity_mw"].sum() / df.capacity_mw.sum() * 100, 0),
              "china_cap": round(df.loc[df.country == "CHN", "capacity_mw"].sum() / df.capacity_mw.sum() * 100, 0)}

# ------------------------------------------- 4. structured missingness ---- #
top = df.groupby("country_long").capacity_mw.sum().nlargest(12).index
fields = {"Commissioning year": df.commissioning_year.notna(), "Owner": df.owner.notna(),
          "Reported generation": rep, "Year of capacity data": df.year_of_capacity_data.notna()}
mat = pd.DataFrame({k: [df.loc[(df.country_long == c) & v, "capacity_mw"].sum() / df.loc[df.country_long == c, "capacity_mw"].sum() * 100
                        for c in top] for k, v in fields.items()}, index=top)
mat.index = mat.index.str.replace("United States of America", "United States")
fig, ax = plt.subplots(figsize=(3.7, 2.35))
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("seq", ["#f4f8fe", "#9dc8f7", "#257de0", "#0e3d7e"])
ax.imshow(mat.values, cmap=cmap, vmin=0, vmax=100, aspect="auto")
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat.values[i, j]
        ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6.8, color="white" if v > 55 else INK)
ax.set_xticks(range(mat.shape[1]), mat.columns, fontsize=7, rotation=0, wrap=True)
ax.set_xticklabels([c.replace(" ", "\n", 1) for c in mat.columns])
ax.set_yticks(range(mat.shape[0]), mat.index, fontsize=7)
ax.tick_params(length=0); ax.xaxis.tick_top()
for sp in ax.spines.values(): sp.set_visible(False)
ax.set_xticks(np.arange(-.5, mat.shape[1]), minor=True); ax.set_yticks(np.arange(-.5, mat.shape[0]), minor=True)
ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="minor", length=0)
save(fig, "f4_missingness")
cov = df.groupby("country").apply(lambda x: x.loc[x.commissioning_year.notna(), "capacity_mw"].sum() / x.capacity_mw.sum())
nums["f4"] = {"year_missing_plants": round(df.commissioning_year.isna().mean() * 100, 0),
              "countries_lt10": int((cov < 0.1).sum()), "matrix": mat.round(0).to_dict()}

# ------------------------------------------- 5. estimate error by fuel ---- #
both = df[df.generation_gwh_2017.notna() & df.estimated_generation_gwh_2017.notna() & (df.generation_gwh_2017 > 0)].copy()
both["ape"] = (both.estimated_generation_gwh_2017 - both.generation_gwh_2017).abs() / both.generation_gwh_2017 * 100
err = both.groupby("primary_fuel").agg(n=("ape", "size"), ape=("ape", "median"))
err = err[err.n >= 50].sort_values("ape")
fig, ax = plt.subplots(figsize=(3.4, 4.25))
yy = np.arange(len(err))
ax.hlines(yy, 1, err.ape, color=GRID, lw=0.8)
ax.scatter(err.ape, yy, s=46, color=BLUE, edgecolor="white", linewidth=1, zorder=3)
ax.set_xscale("log"); ax.set_xlim(4, 40000)
ax.set_yticks(yy, [f"{f}  (n={n:,})" for f, n in zip(err.index, err.n)], fontsize=7)
for v, yv in zip(err.ape, yy):
    ax.text(v * 1.35, yv, f"{v:,.0f}%", va="center", fontsize=6.8, color=INK2)
ax.set_xlabel("Median |estimated − reported| ÷ reported\n2017, log scale")
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}%"))
save(fig, "f5_estimate_error")
nums["f5"] = err.round(1).to_dict()

# ------------------------------------------- 6. US coal utilisation -------- #
cols = [f"generation_gwh_{y}" for y in range(2013, 2020)]
panel = df[(df.country == "USA") & (df.primary_fuel == "Coal")].dropna(subset=cols)
cf = [(panel[c] / (panel.capacity_mw * 8.76)).median() for c in cols]
twh = [panel[c].sum() / 1000 for c in cols]
fig, ax = plt.subplots(figsize=(3.4, 4.15))
years = list(range(2013, 2020))
ax.plot(years, cf, color=BLUE, lw=2, marker="o", ms=4.5, mec="white", mew=1)
ax.set_ylim(0, 0.65); ax.set_xticks(years)
ax.set_ylabel("Median capacity factor")
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.annotate(f"{cf[0]:.0%}", (2013, cf[0]), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=7)
ax.annotate(f"{cf[-1]:.0%}", (2019, cf[-1]), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=7)
save(fig, "f6_us_coal_cf")
nums["f6"] = {"n": len(panel), "cf": [round(x, 3) for x in cf], "twh": [round(x) for x in twh],
              "cap_gw": round(panel.capacity_mw.sum() / 1000)}

# ------------------------------------------- 7. kW per person ------------- #
pop = world.set_index("iso_a3")[["continent", "pop_est"]]
pop.loc["KOS"] = ["Europe", world.loc[world.name == "Kosovo", "pop_est"].iloc[0]]
cty = df.groupby("country").capacity_mw.sum().to_frame().join(pop, how="inner")
cont = (cty.groupby("continent").capacity_mw.sum() * 1000 / cty.groupby("continent").pop_est.sum()).drop("Seven seas (open ocean)", errors="ignore")
cont = cont.drop("Antarctica", errors="ignore").sort_values()
fig, ax = plt.subplots(figsize=(3.4, 4.05))
yy = np.arange(len(cont))
ax.barh(yy, cont.values, height=0.55, color=[BLUE if c == "Africa" else GREY for c in cont.index])
for v, yv in zip(cont.values, yy):
    ax.text(v + 0.04, yv, f"{v:.2f}", va="center", fontsize=6.8, color=INK2)
ax.set_yticks(yy, cont.index, fontsize=7); ax.set_xlabel("Installed capacity per person (kW)")
ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
save(fig, "f7_kw_per_person")
nums["f7"] = {k: round(v, 3) for k, v in cont.items()}

json.dump(nums, open(OUT / "plan_numbers.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in nums.items() if k != "f4"}, indent=1, default=str))
