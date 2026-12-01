"""
Country electricity balance (surplus / deficit) for the data-centre user profile.

Joins the Global Power Plant Database (plant capacity, 2013-2019 generation) with the
Our World in Data energy dataset (country generation, demand and net imports, which OWID
takes from Ember) and looks for relationships a data-centre company deciding where to
expand would care about:

  1. Who has an annual surplus, and how big is it relative to demand?
  2. Is the surplus stable over time, or does it flip (snapshot vs trend)?
  3. Is a surplus related to clean power, demand per person or demand growth?
  4. How complete is the power plant database per country (can we trust its totals)?
  5. How much firm (gas) capacity sits idle, i.e. headroom beyond the annual balance?

Definitions (all energy in TWh, capacity in MW):
  surplus      = generation - demand = -net_imports          (> 0: net exporter)
  surplus_pct  = surplus / demand * 100
  coverage     = sum of plant-level generation in the database / national generation
  implied_cf   = national generation / (database capacity * 8,760 h)
                 (a capacity factor above 1 is physically impossible, so it flags missing plants)
  gas_cf       = national gas generation / (database gas capacity * 8,760 h)

Exploratory analysis script (AI-assisted, Claude), to be reviewed by the group.
Run from the repository root:  python analysis/05_electricity_balance.py
Outputs: data/processed/country_electricity_balance.csv and docs/figures/balance_*.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # render to files only; no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- paths
REPO = Path(__file__).resolve().parent.parent
GPPD_CSV = REPO / "data" / "raw" / "global_power_plant_database.csv"
OWID_CSV = REPO / "data" / "external" / "owid-energy-data.csv"
OUT_CSV = REPO / "data" / "processed" / "country_electricity_balance.csv"
FIG_DIR = REPO / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

GPPD_YEAR = 2019    # last year with reported generation in the power plant database
LATEST_YEAR = 2024  # last year with near-complete country coverage in OWID (2025 is partial)
MIN_DEMAND_TWH = 20  # ignore very small systems in rankings (a 3 TWh country is not a target)
HOURS_PER_YEAR = 8760

# Assumption: a gas fleet can sustainably run at about 60% capacity factor on average
# (maintenance, ramping, plant mix). Headroom = what it could add above today's output.
# Caveat: the database does not separate combined-cycle plants from peaking turbines, which
# are built to run rarely, so countries with many peakers (e.g. the USA) look over-idle.
GAS_CF_CEILING = 0.60

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)


# --------------------------------------------------------------------------- load
def load_owid() -> pd.DataFrame:
    """Country rows of the OWID energy data (drops OWID regional aggregates such as 'World')."""
    o = pd.read_csv(OWID_CSV)
    o = o[o.iso_code.notna() & ~o.iso_code.str.startswith("OWID", na=False)].copy()
    o["surplus"] = o.electricity_generation - o.electricity_demand
    o["surplus_pct"] = o.surplus / o.electricity_demand * 100
    return o


def load_gppd() -> pd.DataFrame:
    """Plant table with one best-available generation value per plant (GWh).

    Order of preference: reported 2019 -> reported 2018 -> reported 2017 -> WRI's
    modelled 2017 estimate. This mixes years slightly but gives every plant a value.
    """
    g = pd.read_csv(GPPD_CSV, low_memory=False)
    g["gen_gwh"] = (
        g.generation_gwh_2019.fillna(g.generation_gwh_2018)
        .fillna(g.generation_gwh_2017)
        .fillna(g.estimated_generation_gwh_2017)
    )
    return g


owid = load_owid()
gppd = load_gppd()

# Sanity check: OWID/Ember define demand = generation + net imports, so surplus = -net imports.
check = (owid.surplus + owid.net_elec_imports).abs().max()
print(f"Identity check |surplus + net imports| max = {check:.2e} TWh (should be ~0)")

# --------------------------------------------------------------------------- join
# Aggregate the plant database to countries (ISO3 code in the 'country' column).
plants = gppd.groupby("country").agg(
    name=("country_long", "first"),
    plants=("name", "size"),
    cap_mw=("capacity_mw", "sum"),
    gppd_gen_twh=("gen_gwh", lambda s: s.sum() / 1000),
)
gas_cap = gppd[gppd.primary_fuel == "Gas"].groupby("country").capacity_mw.sum()
plants["gas_cap_mw"] = gas_cap.reindex(plants.index).fillna(0)

unmatched = sorted(set(plants.index) - set(owid.iso_code))
print(f"Database countries: {len(plants)}; not found in OWID: {unmatched}")

cols = [
    "electricity_generation", "electricity_demand", "net_elec_imports", "surplus",
    "surplus_pct", "low_carbon_share_elec", "fossil_share_elec", "gas_electricity",
    "electricity_demand_per_capita",
]
y_gppd = owid[owid.year == GPPD_YEAR].set_index("iso_code")[cols]
y_last = owid[owid.year == LATEST_YEAR].set_index("iso_code")[cols]

c = plants.join(y_gppd).join(y_last, rsuffix=f"_{LATEST_YEAR}")

# Demand growth between the two snapshot years, as a compound annual growth rate (%/yr).
n_years = LATEST_YEAR - GPPD_YEAR
c["demand_cagr_pct"] = (
    (c[f"electricity_demand_{LATEST_YEAR}"] / c.electricity_demand) ** (1 / n_years) - 1
) * 100

# Data-quality measures (see module docstring).
c["coverage"] = c.gppd_gen_twh / c.electricity_generation
c["implied_cf"] = c.electricity_generation * 1e6 / (c.cap_mw * HOURS_PER_YEAR)
c["gas_cf"] = c.gas_electricity * 1e6 / (c.gas_cap_mw * HOURS_PER_YEAR)
c.loc[c.gas_cap_mw < 500, "gas_cf"] = np.nan  # too little gas capacity for a stable ratio
c["gas_headroom_twh"] = (
    (GAS_CF_CEILING - c.gas_cf).clip(lower=0) * c.gas_cap_mw * HOURS_PER_YEAR / 1e6
)

OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
c.round(4).to_csv(OUT_CSV)
print(f"Wrote {OUT_CSV.relative_to(REPO)} ({len(c)} countries)\n")

big = c[c.electricity_demand >= MIN_DEMAND_TWH]
show = ["name", "electricity_demand", "surplus", "surplus_pct", "low_carbon_share_elec"]

# --------------------------------------------------------------------------- 1. who has a surplus
print(f"=== 1. Largest net exporters / importers in {GPPD_YEAR} (demand >= {MIN_DEMAND_TWH} TWh) ===")
print(big.sort_values("surplus", ascending=False)[show].head(8).round(1))
print(big.sort_values("surplus")[show].head(8).round(1))
print(f"\nMedian |surplus| as % of demand: {big.surplus_pct.abs().median():.1f}%")

print(f"\n=== Largest surplus relative to demand {GPPD_YEAR}, any size (hydro exporters) ===")
small = owid[owid.year == GPPD_YEAR].sort_values("surplus_pct", ascending=False)
print(small[["country", "electricity_demand", "surplus_pct", "hydro_share_elec"]].head(6).round(1))

# --------------------------------------------------------------------------- 2. stability over time
print("\n=== 2. Net imports over time, TWh (negative = exporter) ===")
WATCH = ["DEU", "FRA", "NLD", "IRL", "GBR", "ITA", "SWE", "NOR", "ESP", "USA"]
ts = owid[owid.iso_code.isin(WATCH)].pivot(index="iso_code", columns="year", values="net_elec_imports")
print(ts[[2015, 2019, 2021, 2022, 2023, 2024]].round(1))

# Which large countries changed sign (exporter <-> importer) between the two snapshots?
# Ignore near-balanced systems (|surplus| < 1 TWh in either year), where a sign change is noise.
both_clear = (big.surplus.abs() >= 1) & (big[f"surplus_{LATEST_YEAR}"].abs() >= 1)
flips = big[both_clear & (np.sign(big.surplus) != np.sign(big[f"surplus_{LATEST_YEAR}"]))]
print(f"\nLarge countries whose surplus changed sign {GPPD_YEAR} -> {LATEST_YEAR}: {len(flips)} of {len(big)}")
print(flips[["name", "surplus", f"surplus_{LATEST_YEAR}"]].round(1).sort_values("surplus"))

# --------------------------------------------------------------------------- 3. relationships
print(f"\n=== 3. Spearman rank correlations, {LATEST_YEAR} values, demand >= {MIN_DEMAND_TWH} TWh ===")
rel = big[[f"surplus_pct_{LATEST_YEAR}", f"low_carbon_share_elec_{LATEST_YEAR}",
           f"electricity_demand_per_capita_{LATEST_YEAR}", "demand_cagr_pct"]].dropna()
rel.columns = ["surplus_pct", "low_carbon_share", "demand_per_capita", "demand_growth"]
print(rel.corr(method="spearman").round(2))

print(f"\nFastest demand growth {GPPD_YEAR}-{LATEST_YEAR} (%/yr):")
print(big.sort_values("demand_cagr_pct", ascending=False)[["name", "electricity_demand", "demand_cagr_pct"]].head(8).round(1))

# Shortlist: clean, exporting systems (the 'sweet spot' for a data-centre company).
sweet = big[(big[f"surplus_pct_{LATEST_YEAR}"] > 0) & (big[f"low_carbon_share_elec_{LATEST_YEAR}"] >= 50)]
print(f"\nShortlist {LATEST_YEAR}: net exporter AND >= 50% low-carbon electricity ({len(sweet)} countries)")
print(sweet.sort_values(f"surplus_{LATEST_YEAR}", ascending=False)[
    ["name", f"electricity_demand_{LATEST_YEAR}", f"surplus_{LATEST_YEAR}",
     f"surplus_pct_{LATEST_YEAR}", f"low_carbon_share_elec_{LATEST_YEAR}", "demand_cagr_pct"]].round(1))

# --------------------------------------------------------------------------- 4. data quality
print(f"\n=== 4. Power plant database completeness vs national totals ({GPPD_YEAR}) ===")
world_cov = c.gppd_gen_twh.sum() / c.electricity_generation.sum()
print(f"World: database plants account for {world_cov:.0%} of national generation")
print(c.coverage.describe().round(2))
impossible = c[c.implied_cf > 1]
print(f"Countries with implied capacity factor > 1 (database misses capacity): {len(impossible)}")
print(impossible[["name", "cap_mw", "electricity_generation", "implied_cf"]].round(2))

# --------------------------------------------------------------------------- 5. firm headroom
print(f"\n=== 5. Idle gas capacity, {GPPD_YEAR} (headroom to a {GAS_CF_CEILING:.0%} capacity factor) ===")
# Only trust countries where the database captures most of the system.
ok = c[(c.coverage.between(0.8, 1.2)) & c.gas_cf.notna() & (c.electricity_demand >= MIN_DEMAND_TWH)]
print(ok.sort_values("gas_headroom_twh", ascending=False)[
    ["name", "gas_cap_mw", "gas_cf", "gas_headroom_twh", "surplus"]].head(10).round(2))

# =========================================================================== figures
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
EXPORT, IMPORT, NEUTRAL = "#2a7f62", "#b5473a", "#888888"

# Figure A: diverging bars of the latest surplus (largest 12 each side).
s = big[f"surplus_{LATEST_YEAR}"].dropna().sort_values()
sel = pd.concat([s.head(12), s.tail(12)])
fig, ax = plt.subplots(figsize=(6.5, 6))
ax.barh(c.loc[sel.index, "name"], sel, color=np.where(sel > 0, EXPORT, IMPORT))
ax.axvline(0, color="black", lw=0.6)
ax.set_xlabel(f"Surplus = generation - demand, {LATEST_YEAR} (TWh)")
ax.set_title("Largest net electricity exporters (green) and importers (red)")
fig.tight_layout(); fig.savefig(FIG_DIR / "balance_surplus_bars.png", dpi=160); plt.close(fig)

# Figure B: surplus over time for selected countries (shows why a single year misleads).
fig, ax = plt.subplots(figsize=(7, 4))
for iso in ["FRA", "DEU", "SWE", "NLD", "IRL", "GBR", "ITA"]:
    sub = owid[(owid.iso_code == iso) & (owid.year >= 2000)]
    ax.plot(sub.year, sub.surplus, lw=1.6, label=sub.country.iloc[0])
ax.axhline(0, color="black", lw=0.6)
ax.axvline(GPPD_YEAR, color=NEUTRAL, ls="--", lw=0.8)
ax.text(GPPD_YEAR + 0.2, ax.get_ylim()[1] * 0.9, "power plant\ndatabase year", color=NEUTRAL, fontsize=8)
ax.set_ylabel("Surplus (TWh, > 0 = net exporter)")
ax.set_title("Electricity surplus over time")
ax.legend(ncol=4, fontsize=8, frameon=False, loc="lower left")
fig.tight_layout(); fig.savefig(FIG_DIR / "balance_surplus_trend.png", dpi=160); plt.close(fig)

# Figure C: surplus % vs low-carbon share (sweet-spot quadrant), size = demand.
d = big.dropna(subset=[f"surplus_pct_{LATEST_YEAR}", f"low_carbon_share_elec_{LATEST_YEAR}"])
x, y = d[f"low_carbon_share_elec_{LATEST_YEAR}"], d[f"surplus_pct_{LATEST_YEAR}"].clip(-40, 40)
fig, ax = plt.subplots(figsize=(7, 5))
ax.scatter(x, y, s=np.sqrt(d[f"electricity_demand_{LATEST_YEAR}"]) * 6, alpha=0.55,
           color=np.where(y > 0, EXPORT, IMPORT), edgecolor="white", lw=0.5)
ax.axhline(0, color="black", lw=0.6); ax.axvline(50, color=NEUTRAL, ls="--", lw=0.8)
# Label only the notable points; the cluster around zero would otherwise be unreadable.
LABEL = {"FRA", "SWE", "NOR", "CHE", "CAN", "NLD", "IRL", "DEU", "ITA", "HUN", "PRT", "THA",
         "USA", "CHN", "IND", "BRA", "ESP"}
for iso in d.index.intersection(list(LABEL)):
    ax.annotate(d.loc[iso, "name"], (x[iso], y[iso]), fontsize=7, xytext=(4, 3), textcoords="offset points")
# Quadrant label placed in axes coordinates so it always stays inside the plot.
ax.text(0.52, 0.97, "clean and exporting", color=EXPORT, fontsize=8, transform=ax.transAxes, va="top")
ax.set_xlabel(f"Low-carbon share of electricity, {LATEST_YEAR} (%)")
ax.set_ylabel(f"Surplus as % of demand, {LATEST_YEAR} (clipped to ±40)")
ax.set_title("Surplus is unrelated to how clean a grid is (marker area = demand)")
fig.tight_layout(); fig.savefig(FIG_DIR / "balance_surplus_vs_lowcarbon.png", dpi=160); plt.close(fig)

# Figure D: database coverage vs national generation (data-quality view).
d = c.dropna(subset=["coverage", "electricity_generation"])
d = d[d.electricity_generation > 1]
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.scatter(d.electricity_generation, d.coverage.clip(upper=2), s=14, alpha=0.6, color="#3b6ea8")
ax.set_xscale("log")
ax.axhline(1, color="black", lw=0.6)
ax.axhspan(0.8, 1.2, color=EXPORT, alpha=0.08)
for iso in d.index:
    gen, cov = d.loc[iso, "electricity_generation"], d.loc[iso, "coverage"]
    # Label large systems and clear outliers among mid-sized systems only (avoids overlaps).
    if gen > 2000 or (gen > 15 and (cov < 0.3 or cov > 1.4)):
        ax.annotate(d.loc[iso, "name"], (d.loc[iso, "electricity_generation"], min(d.loc[iso, "coverage"], 2)),
                    fontsize=7, xytext=(3, 2), textcoords="offset points")
ax.set_xlabel(f"National generation {GPPD_YEAR} (TWh, log scale)")
ax.set_ylabel("Database plant generation ÷ national generation")
ax.set_title("How much of each country's power the plant database captures (band = ±20%)")
fig.tight_layout(); fig.savefig(FIG_DIR / "balance_gppd_coverage.png", dpi=160); plt.close(fig)

print(f"\nFigures written to {FIG_DIR.relative_to(REPO)}/")
