# BrickView: Real Estate Analytics Platform

A SQL + Streamlit dashboard for exploring real estate listings, agent
performance, sales trends, and buyer/financing behavior.

## ⚠️ Note on the dataset

The brief references 5 source files (`listings_final_expanded.json`,
`property_attributes_final_expanded.json`, `agents_cleaned.json`,
`sales_cleaned.csv`, `buyers_cleaned.json`) that weren't attached to the
problem-statement doc and weren't found locally. `scripts/generate_data.py`
synthesizes realistic substitutes with the exact schema from the brief —
3,000 listings across 10 US cities, 40 agents, 2,050 completed sales (the
rest still active/unsold), and matching buyer records — with deliberate
messiness the brief asks us to handle: listings nest `latitude`/`longitude`
under a `location` object (needs flattening), dates arrive in 3 different
formats, and booleans arrive as `"Yes"/"No"` or `0/1` (needs standardizing).

**To use the real dataset instead:** drop the 5 real files into `data/raw/`
with the same names/columns and re-run `python scripts/load_to_sql.py` — no
other code changes needed as long as the schema matches.

## Project structure

```
BrickView_Real_Estate_Analytics_Platform/
├── venv/                             # local virtualenv (Python 3.13)
├── data/raw/                         # 5 raw source files (JSON/CSV)
├── scripts/
│   ├── generate_data.py              # synthesizes the raw source files
│   ├── load_to_sql.py                # flatten/standardize -> normalized SQLite schema
│   └── queries.py                    # 30 SQL insight queries, grouped by category
├── db/brickview.db                   # SQLite database (5 tables, 2 views, indexes)
├── app/streamlit_app.py              # Streamlit app: Filters, Visualizations, CRUD, SQL Queries
├── requirements.txt
└── run_pipeline.sh                   # generate data -> load into SQLite, end to end
```

## How to run

```bash
cd ~/Desktop/BrickView_Real_Estate_Analytics_Platform
source venv/bin/activate

# 1. Full pipeline (generate raw data, build the SQLite database)
./run_pipeline.sh

# 2. Launch the app
streamlit run app/streamlit_app.py
```

## Methodology

**1. Data preparation** (`scripts/load_to_sql.py`)
Reads the raw JSON/CSV files, flattens the nested `location` object in
listings into `Latitude`/`Longitude` columns, standardizes mixed date formats
to ISO (`YYYY-MM-DD`), and standardizes boolean-like fields (`Is_Rented`,
`Parking_Available`, `Power_Backup`, `Loan_Taken`) to `0`/`1`.

**2. Database creation**
Normalized SQLite schema: `agents`, `listings` (FK → agents), `property_attributes`
(1:1 with listings), `sales` (FK → listings), `buyers` (FK → sales). Indexes on
all foreign keys plus `City`, `Property_Type`, and `Sale_Date`. Two views —
`vw_listing_full` (listings + attributes + agent) and `vw_sales_full`
(sales + listing + buyer) — for fast, denormalized reads.

**3. SQL analysis** (`scripts/queries.py`)
30 queries across the 4 categories from the brief — Property & Pricing
Analysis (10), Sales & Market Performance (8), Agent Performance (7), Buyer &
Financing Behavior (5) — all verified to execute cleanly against the database.

**4. Streamlit app** (`app/streamlit_app.py`), 4 pages:
- **🎛️ Filters & Explore**: multi-select city, property type, price slider,
  agent dropdown, listed-date range, live map of matching listings, results table.
- **📈 Visualizations**: avg price by city (bar), property-type mix (pie),
  listings by city (bar), monthly sales vs. new-listings trend (line), plus a
  drill-down picker over the saved SQL queries.
- **🛠️ CRUD Operations**: full Create/Read/Update/Delete for all 5 tables
  (`agents`, `listings`, `property_attributes`, `sales`, `buyers`).
- **🧮 SQL Queries**: all 30 queries in expandable drop-downs, each showing
  the SQL text and its live result table.

## Results

- Normalized 5-table SQLite schema with 2 views and 7 indexes.
- 30 SQL queries (brief asks for 15+), all verified against the database.
- Streamlit app with filtering, map + 4 chart types, full CRUD, and a SQL
  query explorer — all 4 pages verified to run without errors via
  `streamlit.testing.v1.AppTest`.

## Deliverables checklist

- [x] Cleaned data + SQL schema — `scripts/load_to_sql.py`, `db/brickview.db`
- [x] 15+ SQL queries for insights/KPIs — `scripts/queries.py` (30 queries)
- [x] Streamlit app with filtering, visuals, CRUD, agent/property dashboards — `app/streamlit_app.py`
- [x] Documentation of approach and results — this file
