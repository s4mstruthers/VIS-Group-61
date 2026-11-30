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

## Headroom prototype (data-centre siting, mock-up v4)

A second app on the `headroom-prototype` branch, beside the map prototype above. It answers
*which countries can power a new data centre with renewable electricity?* with six linked views.

```bash
python siting_app.py      # then open http://127.0.0.1:8051 (app.py keeps 8050)
```

| View | Task | Interaction |
|---|---|---|
| 1 Economy, scale and share | T1 | click a dot to shortlist; box/lasso in any panel filters views 1, 2 and 4 |
| 2 More renewables than wealth predicts | T6 | click a dot to shortlist |
| 3 Plant output: level and yearly stability | T5 | hover for the quartiles |
| 4 What countries build, and generate | T2 T4 | click a row to shortlist/focus; click a header to sort |
| 5 Where in the country | T3 | pick the cell size; box/lasso cells to fill view 6 |
| 6 Plants in the region | T7 | click a plant for its card |

The shortlist sits in the header: click a name to show it in views 5 and 6, × to remove it,
*export* to download the shortlist as CSV. Code lives in `headroom/` (one file per view in
`headroom/views/`, settings in `headroom/config.py`, derived data in `headroom/data.py`, styling in
`headroom/assets/headroom.css`). It reuses `vis_tool/data.py` for loading.

Known limits (also in the mock-up's "still weak" list): no demand data, so capacity per person stands in
for surplus; the GDP fit is one model (R² 0.40, 145 countries); view 3 is 93 % US plants; many
countries (Norway included) have no commissioning years or reported generation, so they show
"unknown" and hatched bars.

## What is in the repository

```
app.py                  Entry point: layout + callbacks that link the views
vis_tool/
  config.py             Paths, fuel groupings, fixed fuel → colour mapping
  data.py               Loads the CSV, derives attributes (fuel group, age, capacity factor,
                        data confidence) and the country-level table
  main.py               Dash app object
  views/                One file per view: plant_map, fleet_age, fuel_mix, menu
  assets/               CSS from the course's Dash template
data/
  raw/                  Original WRI files, unedited (CSV + README + release notes)
  external/             Natural Earth countries (public domain): population CSV + low-res boundaries
  processed/            Generated tables (run `python -m vis_tool.data`)
analysis/               Exploratory scripts behind the project plan (numbered, run in order)
docs/                   figures/ (plan charts as PDF), meetings/ (dated notes), feedback/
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
* Country population: Natural Earth 1:110m admin-0 countries (public domain), as shipped with GeoPandas.
* Dash/Plotly starting structure and CSS: the course's Dash framework template.
