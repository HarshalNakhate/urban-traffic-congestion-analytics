# UI, PYTHON ANALYTICS & EXCEL REPORTING SPECIFICATION

## 1. Interactive Web Dashboard (`dashboard/`) — Visual & Layout Spec
Replicate the dark-mode operational command center aesthetic:
- **Theme Palette:**
  - App Background: `#0B0E14` (Deep Obsidian)
  - Card Surface: `#131722` with `1px solid #1F2633` border and `8px` border-radius
  - Primary Text: `#F3F4F6` | Muted Labels: `#9CA3AF`
  - Borough Bar Colors:
    - Manhattan: `#EF4444` (Coral Red)
    - Brooklyn: `#F97316` (Vibrant Orange)
    - Queens: `#EAB308` (Amber Yellow)
    - Bronx: `#A855F7` (Electric Purple)
    - Staten Island: `#38BDF8` (Sky Blue)

### Dashboard Grid Layout
1. **Top Header & Interactive 24-Hour Timeline Bar:**
   - Title: *Urban Traffic Congestion & Accident Hotspot Analytics* + Borough/Date filters.
   - Interactive Timeline (`12AM` to `12AM` in 2-hour ticks) with toggleable series (`Today`, `Yesterday`) and a draggable/clickable hour selector that dynamically updates dashboard metrics.
2. **Row 1 — Left Card: `Congestion by Borough` (Bar Chart):**
   - Y-Axis: `Avg congestion score` (`0` to `100`).
   - X-Axis: `Manhattan`, `Brooklyn`, `Queens`, `Bronx`, `Staten Island` using the exact 5-color palette above.
3. **Row 1 — Right Card: `Weekly Congestion Heatmap` (7×24 Matrix):**
   - Rows: `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat`, `Sun`.
   - Columns: `0` through `23` (Hours).
   - Color Scale: Muted Olive Green (`#4D7C5B`, low congestion) → Transition Amber → Bright Crimson Red (`#DC2626`, peak windows `7–9 AM` and `4–7 PM`).
   - Caption below grid: *"Green = low congestion · Red = high. Peak windows 7–9AM, 4–7PM."*
4. **Row 2 — Left Card: `Highest Risk Corridors` (Interactive Table):**
   - Columns: `Street` | `Borough` | `Risk Score` | `Incidents` | `Trend`
   - Default Ranked Rows:
     1. `Atlantic Ave` | `Brooklyn` | Badge `89` (Red) | `24` | `↑` (Red)
     2. `Grand Concourse` | `Bronx` | Badge `85` (Red) | `19` | `↓` (Green)
     3. `Queens Blvd` | `Queens` | Badge `82` (Red) | `21` | `↑` (Red)
     4. `Hylan Blvd` | `Staten Island` | Badge `76` (Orange) | `12` | `↓` (Green)
     5. `Northern Blvd` | `Queens` | Badge `74` (Orange) | `18` | `↑` (Red)
     6. `Flatbush Ave` | `Brooklyn` | Badge `71` (Orange) | `15` | `↓` (Green)
     7. `Fordham Rd` | `Bronx` | Badge `68` (Orange) | `14` | `↑` (Red)
     8. `2nd Ave` | `Manhattan` | Badge `65` (Orange) | `11` | `↓` (Green)
   - Clicking any row opens a **Targeted Intervention Drawer/Modal** showing hourly risk breakdown and recommended officer/signal deployment.
5. **Row 2 — Right Card: `Resource Deployment History` (Multi-Line Chart):**
   - X-Axis: Daily dates (e.g., `2/16` to `3/1`).
   - Y-Axis: Active unit count (`0` to `8`).
   - 3 Smooth Lines with markers:
     - `Officers` (`#38BDF8` Cyan)
     - `Signal Units` (`#C084FC` Purple)
     - `VMS Boards` (`#4ADE80` Mint Green)
6. **Row 3 — Geospatial Hotspot Map & Intervention Simulator Tab:**
   - Interactive Leaflet/Mapbox dark map displaying accident clusters sized by severity and colored by risk score, plus a "Simulate Intervention" slider showing projected congestion/accident reduction.

---

## 2. Python Analytics Modules (`scripts/`)
- `timeseries_analysis.py`: Computes 7-day moving averages, detects peak-hour anomalies (Z-score > 2.0), and outputs `data/processed/hourly_forecasts.json`.
- `geospatial_hotspots.py`: Runs `scikit-learn` DBSCAN clustering on `(latitude, longitude)` weighted by `severity_weight` to identify exact intersection hotspots and exports `exports/hotspot_clusters.geojson` + standalone `reports/hotspot_map.html`.

---

## 3. Excel Monthly Traffic & Safety Report (`reports/Monthly_Traffic_Safety_Report.xlsx`)
Generated programmatically via `openpyxl` with styled headers, auto-fitted column widths, number formatting, and native charts:
- **Tab 1 (`Executive_Summary`):** Monthly KPI cards (Total Incidents, Avg Congestion Index, Fatal/Severe Rate, Top Risk Corridor) + Embedded Bar Chart.
- **Tab 2 (`Corridor_Risk_Ranking`):** Full corridor table with Red/Amber/Green conditional formatting on `Risk Score` and recommended interventions.
- **Tab 3 (`Hourly_Congestion_Matrix`):** 7×24 heatmap table with Excel 3-Color Scale conditional formatting.
- **Tab 4 (`Intervention_Action_Plan`):** Prioritized schedule of high-risk locations and hours for traffic police and signal engineers.

---

## 4. Power BI / Tableau Integration (`docs/BI_DASHBOARD_GUIDE.md`)
- Export normalized star-schema tables (`dim_locations.csv`, `fact_traffic.csv`, `fact_accidents.csv`, `fact_deployments.csv`) to `exports/bi_ready/`.
- Include copy-paste DAX measures (`Risk Score`, `Peak Hour Congestion %`, `MoM Incident Delta`) and step-by-step setup instructions for Power BI Desktop and Tableau Public.