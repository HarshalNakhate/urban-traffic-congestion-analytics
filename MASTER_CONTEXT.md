# MASTER CONTEXT: Urban Traffic Congestion & Accident Hotspot Analytics

## 1. Project Overview
An end-to-end data analytics, engineering, and interactive visualization platform designed to analyze urban traffic volume, accident locations, peak-hour congestion, and road safety interventions across NYC boroughs (Manhattan, Brooklyn, Queens, Bronx, Staten Island).

## 2. Core Objectives & Unique Value Proposition
- **Multi-Layer Analytics Pipeline:** Synthesize realistic, high-granularity traffic and crash datasets, store them in a normalized relational database, run statistical/geospatial Python models, and generate executive Excel reports.
- **Unique Feature — High-Risk Intervention Engine:** A composite `Risk_Score` algorithm (0–100) combining accident severity, traffic volume density, and historical trend velocity to pinpoint exact high-risk corridors and peak-hour windows (e.g., 7–9 AM, 4–7 PM) for targeted resource deployment (Traffic Officers, Signal Timing Units, VMS Boards).
- **Interactive Command Center UI:** A sleek, dark-mode web dashboard (inspired by modern urban mobility ops centers) plus Power BI/Tableau-ready exports.

## 3. Tech Stack & Deliverables
1. **Database (`SQL`):** SQLite (`traffic_analytics.db`) + PostgreSQL-compatible DDL/DML scripts (`sql/schema.sql`, `sql/analytical_queries.sql`) covering Roads/Corridors, Locations/Boroughs, Accidents, Traffic_Volume, and Resource_Deployments.
2. **Data & Analytics (`Python 3.10+`):**
   - Synthetic realistic data generator (`scripts/generate_data.py`) producing 12 months of hourly traffic and crash logs across major corridors (Atlantic Ave, Grand Concourse, Queens Blvd, Hylan Blvd, Northern Blvd, Flatbush Ave, Fordham Rd, 2nd Ave).
   - Time-series decomposition & peak-hour forecasting (`scripts/timeseries_analysis.py`).
   - Geospatial hotspot clustering (DBSCAN / KDE) & interactive Folium heatmap (`scripts/geospatial_hotspots.py`).
3. **Automated Reporting (`Excel`):** Automated multi-sheet workbook generator (`scripts/generate_excel_report.py` using `openpyxl`) producing `reports/Monthly_Traffic_Safety_Report.xlsx` with KPI summaries, conditional-formatted risk tables, and native Excel charts.
4. **BI & Visualization (`Dashboard Web App` + `BI Exports`):**
   - A full-stack/interactive React + Tailwind CSS (or Next.js / Vite) dark-mode dashboard (`dashboard/`) replicating the exact visual layout:
     - Top 24-hour timeline scrubber (`12AM` to `12AM` comparing Today vs. Yesterday).
     - **Congestion by Borough** bar chart (Manhattan, Brooklyn, Queens, Bronx, Staten Island).
     - **Weekly Congestion Heatmap** (Mon–Sun × Hours 0–23 color-coded green-to-red).
     - **Highest Risk Corridors** table (Street, Borough, Color-coded Risk Score badge, Incidents, Trend arrows).
     - **Resource Deployment History** multi-line chart (Officers, Signal Units, VMS Boards).
     - Embedded Geospatial Hotspot Map & Intervention Simulator.
   - Clean star-schema CSV exports (`exports/bi_ready/`) + DAX/calculated field documentation (`docs/BI_DASHBOARD_GUIDE.md`) for Power BI and Tableau.

## 4. Directory Structure
```text
Urban Traffic Congestion and Accident Hotspot Analytics/
├── MASTER_CONTEXT.md
├── ARCHITECTURE_AND_SCHEMA.md
├── UI_AND_ANALYTICS_SPEC.md
├── EXECUTION_PLAN.md
├── README.md
├── requirements.txt
├── data/
│   ├── raw/
│   └── processed/
├── sql/
│   ├── schema.sql
│   ├── seed_data.sql
│   └── analytical_queries.sql
├── scripts/
│   ├── generate_data.py
│   ├── etl_to_sqlite.py
│   ├── timeseries_analysis.py
│   ├── geospatial_hotspots.py
│   └── generate_excel_report.py
├── exports/
│   └── bi_ready/
├── reports/
│   └── Monthly_Traffic_Safety_Report.xlsx
└── dashboard/
    ├── package.json
    ├── index.html
    └── src/