# EXECUTION PLAN (SINGLE-PROMPT BUILD ORDER)

Execute the following phases in order until the entire repository is complete and verified:

1. **Scaffold & Dependencies:** Create all folders (`data/raw`, `data/processed`, `sql`, `scripts`, `exports/bi_ready`, `reports`, `docs`, `dashboard`) and `requirements.txt` (`pandas`, `numpy`, `scikit-learn`, `openpyxl`, `folium`, `sqlalchemy`).
2. **Database & Synthetic Data Generation:**
   - Write `sql/schema.sql` and `sql/analytical_queries.sql`.
   - Write and run `scripts/generate_data.py` + `scripts/etl_to_sqlite.py` to populate `data/traffic_analytics.db` and export BI-ready CSVs to `exports/bi_ready/`.
3. **Python Time-Series & Geospatial Analytics:**
   - Write and run `scripts/timeseries_analysis.py` and `scripts/geospatial_hotspots.py` to produce `reports/hotspot_map.html` and JSON data payloads for the frontend.
4. **Automated Excel Report:**
   - Write and run `scripts/generate_excel_report.py` to create and verify `reports/Monthly_Traffic_Safety_Report.xlsx`.
5. **Interactive Dark-Mode Dashboard (`dashboard/`):**
   - Scaffold a Vite + React + Tailwind CSS + Recharts/Lucide app inside `dashboard/`.
   - Wire all 5 core visual widgets (`Timeline Scrubber`, `Congestion by Borough`, `Weekly Congestion Heatmap`, `Highest Risk Corridors` with interactive Intervention Modal, and `Resource Deployment History`) plus the `Geospatial Hotspot Map` view directly to the generated JSON analytics datasets.
6. **Documentation & One-Command Runner:**
   - Write `README.md` (with setup instructions and architecture diagram) and `docs/BI_DASHBOARD_GUIDE.md` (Power BI DAX & Tableau instructions).
   - Create `run_pipeline.py` so running a single command regenerates the entire database, analytics, Excel workbook, and dashboard data.
   - Run a final verification check confirming `data/traffic_analytics.db`, `reports/Monthly_Traffic_Safety_Report.xlsx`, `reports/hotspot_map.html`, and `dashboard` build cleanly with zero errors.