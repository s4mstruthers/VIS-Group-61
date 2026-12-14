# VIS Group 61 — Global Power Plant Explorer

Interactive visualization tool for the **Global Power Plant Database** (World Resources Institute, v1.3.0),
built for the TU/e Visualization course group project (2026–2027, Q2).

> Working title: *Power Plant Explorer*. Rename it once the group agrees on a tool name.

**Team:** Sam Struthers · _name_ · _name_ · _name_ (fill in names and student numbers)

---

## Run the tool

Requirements: Python 3.10 or newer, Git.

```bash
git clone https://github.com/s4mstruthers/VIS-Group-61.git
cd VIS-Group-61

# Option A: conda
conda create -n vis61 python=3.11 -y
conda activate vis61

# Option B: venv
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
python app.py
```

Open the link printed in the terminal (normally <http://127.0.0.1:8050>).
The base map needs an internet connection. To run fully offline, set `MAP_STYLE = "white-bg"` in
`vis_tool/config.py`.

## Siting screen prototype (data-centre siting, mock-up v5)

A second app, beside the map prototype above (`siting_app.py`, port 8051). It asks
*where is renewable power strong enough to study for a new data centre?* with six linked views.

```bash
python siting_app.py      # then open http://127.0.0.1:8051 (app.py keeps 8050)
```

| View | Task | Interaction |
|---|---|---|
| A The needs against each other (share, kW per person, diversity) | T1 T2 (high) | click a dot to shortlist; box/lasso in any panel filters views A, B and D; brushes in different panels combine (AND) |
| B How much of each number is reported | T5 | click a row to shortlist/focus |
| C Plant output: level and yearly stability | T4 | shows the focused country's share of each source; hover for the quartiles |
| D What countries build, and generate (each source as % of the country's renewable capacity, one 0–100% scale) | T3 | click a row to shortlist/focus; click a header to sort |
| E Where in the country (hex area = capacity) | T6 | pick the cell size; box/lasso cells to fill view F |
| F Plants in the region (capacity, 2017 output, reported or modelled, data source) | T7 | click a plant for its card |
| Export shortlist button | T1 | downloads the shortlist with its values as CSV |

Task numbers follow the group's final list, T1 to T7. Code lives in `headroom/` (one
file per view in `headroom/views/`, settings in `headroom/config.py`, derived data in
`headroom/data.py`, styling in `headroom/assets/headroom.css`). It reuses `vis_tool/data.py`.

Known limits: no demand data, so the tool screens for strong renewable supply, not spare power;
view C is 93 % US plants; in 110 of 145 countries no renewable output is reported, so most values
are modelled and drawn hatched. The per-source coverage in view B is an external constant
(`DATABASE_COVERAGE` in `headroom/config.py`, WRI technical note Table 2).

## What is in the repository

```
app.py                  Map prototype entry point: layout + callbacks that link the views
siting_app.py           Siting screen entry point (port 8051): layout + callbacks for views A to F
vis_tool/
  config.py             Paths, fuel groupings, fixed fuel → colour mapping
  data.py               Loads the CSV, derives attributes (fuel group, age, capacity factor,
                        data confidence) and the country-level table
  main.py               Dash app object
  views/                One file per view: plant_map, fleet_age, fuel_mix, menu
  assets/               CSS from the course's Dash template
headroom/               Siting screen: config, derived data, country outlines, one file per
                        view in views/, styling in assets/headroom.css
data/
  raw/                  Original WRI files, unedited (CSV + README + release notes)
  external/             Natural Earth country population (public domain), for kW per person;
                        OWID/Ember country electricity balance (generation, demand, net imports)
  processed/            Generated tables (run `python -m vis_tool.data`)
analysis/               Exploratory scripts behind the project plan (numbered, run in order)
docs/                   Figures and notes for the report
```

## Current state (interim)

A first linked prototype with three views:

| View | Shows | Interaction |
|---|---|---|
| Plant map | every plant at its location; colour = fuel, size = capacity | zoom/pan; lasso/box select filters the other views |
| Fleet age | capacity commissioned per 5-year bin, fossil left of the axis, renewables right | box-select years → map highlights those plants |
| Fuel mix | share of plants vs share of capacity per fuel | click a fuel → map highlights it |

Global filters (fuel class, minimum capacity, data confidence) apply to every view.

## Derived attributes (see `vis_tool/data.py`)

| Attribute | Definition |
|---|---|
| `fuel_group` | 15 raw fuels folded into 8 display groups (smallest fuels → Other) |
| `fuel_class` | Fossil / Nuclear / Renewable / Other |
| `age` | 2021 − `commissioning_year` (missing for about half of all plants) |
| `cf_<year>` | capacity factor = reported generation ÷ (capacity × 8,760 h) |
| `confidence_2017` | Reported > Fuel-specific model > Capacity-factor baseline > No estimate |
| country `fossil_median_year` | capacity-weighted median commissioning year of dated fossil plants |
| country `fuel_hhi` | Herfindahl index of the fuel mix (1 = one fuel only) |
| country `kw_per_person` | capacity ÷ Natural Earth population estimate |

## Working together

* `main` should always run. Work on a branch per feature (`git switch -c map-selection`), open a pull
  request, and let one other member review it before merging.
* Pull before you start (`git pull`), commit small, write clear messages.
* **Mark code origin.** The brief asks us to make clear what we wrote ourselves, what came from libraries
  and what was AI-assisted. Every file has a header saying so; keep it accurate when you edit, e.g.
  `# Own code (Name)` or `# AI-assisted (Claude), reviewed by Name`.
* Cite any code copied from elsewhere in a comment with its URL.

## Data and licences

* Global Power Plant Database v1.3.0 — Global Energy Observatory, Google, KTH Royal Institute of Technology
  in Stockholm, Enipedia, World Resources Institute (2019). Published on Resource Watch and Google Earth
  Engine. Licence: CC BY 4.0. See `data/raw/README.txt`.
* Methodology: Byers et al. (2021), *A Global Database of Power Plants*, WRI Technical Note; Yin et al.
  (2020), *Estimating Power Plant Generation in the Global Power Plant Database*, WRI Technical Note.
* Country electricity generation, demand and net imports: Our World in Data energy dataset
  (`data/external/owid-energy-data.csv` + codebook), downloaded 2026-11-28 from
  <https://github.com/owid/energy-data> (commit f8de88a). The electricity columns come from Ember,
  *Yearly Electricity Data*. Licence: CC BY 4.0. Used by `analysis/05_electricity_balance.py`.
* Country population: Natural Earth 1:110m admin-0 countries (public domain), as shipped with GeoPandas.
* Country outlines (siting screen, view E): Natural Earth 1:50m admin-0 countries v5.1.2 (public domain),
  slimmed into `data/external/naturalearth_50m/` by `python -m headroom.boundaries`.
* Dash/Plotly starting structure and CSS: the course's Dash framework template.
