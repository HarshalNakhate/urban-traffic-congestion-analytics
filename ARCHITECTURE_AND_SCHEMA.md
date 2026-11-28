```markdown
# ARCHITECTURE & DATABASE SCHEMA

## 1. Relational Database Schema (`sql/schema.sql`)
Target Engine: SQLite (local zero-config execution) with standard ANSI SQL syntax compatible with PostgreSQL.

### Table 1: `locations`
- `location_id` (INTEGER PRIMARY KEY)
- `borough` (TEXT NOT NULL) — `'Manhattan'`, `'Brooklyn'`, `'Queens'`, `'Bronx'`, `'Staten Island'`
- `corridor_name` (TEXT NOT NULL) — e.g., `'Atlantic Ave'`, `'Grand Concourse'`, `'Queens Blvd'`, `'Hylan Blvd'`, `'Northern Blvd'`, `'Flatbush Ave'`, `'Fordham Rd'`, `'2nd Ave'`
- `latitude` (REAL NOT NULL)
- `longitude` (REAL NOT NULL)
- `road_type` (TEXT) — `'Arterial'`, `'Highway'`, `'Boulevard'`, `'Avenue'`
- `speed_limit_mph` (INTEGER)
- `lanes` (INTEGER)

### Table 2: `traffic_volume`
- `record_id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `location_id` (INTEGER REFERENCES `locations(location_id)`)
- `timestamp` (DATETIME NOT NULL)
- `hour_of_day` (INTEGER CHECK(hour_of_day BETWEEN 0 AND 23))
- `day_of_week` (TEXT) — `'Mon'` through `'Sun'`
- `vehicle_count` (INTEGER NOT NULL)
- `avg_speed_mph` (REAL NOT NULL)
- `congestion_score` (REAL NOT NULL) — Normalized `0` to `100`

### Table 3: `accidents`
- `accident_id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `location_id` (INTEGER REFERENCES `locations(location_id)`)
- `timestamp` (DATETIME NOT NULL)
- `severity` (TEXT CHECK(severity IN ('Minor', 'Moderate', 'Severe', 'Fatal')))
- `severity_weight` (INTEGER) — `Minor=1, Moderate=3, Severe=7, Fatal=15`
- `casualties` (INTEGER DEFAULT 0)
- `weather_condition` (TEXT) — `'Clear'`, `'Rain'`, `'Snow'`, `'Fog'`
- `contributing_factor` (TEXT) — `'Speeding'`, `'Distracted Driving'`, `'Failure to Yield'`, `'Signal Violation'`, `'Weather'`

### Table 4: `resource_deployments`
- `deployment_id` (INTEGER PRIMARY KEY AUTOINCREMENT)
- `deployment_date` (DATE NOT NULL)
- `location_id` (INTEGER REFERENCES `locations(location_id)`)
- `officers_assigned` (INTEGER DEFAULT 0)
- `signal_units_active` (INTEGER DEFAULT 0)
- `vms_boards_deployed` (INTEGER DEFAULT 0)
- `post_intervention_risk_delta` (REAL)

---

## 2. Unique Feature: High-Risk Location & Peak-Hour Formula
Every corridor and hour window `(location_id, hour_of_day)` is scored using the **Composite Intervention Risk Index (`0–100`)**:

$$\text{Risk\_Score} = \min\left(100,\; 0.40 \cdot S_{\text{accident}} + 0.35 \cdot C_{\text{congestion}} + 0.25 \cdot V_{\text{trend}}\right)$$

Where:
- **$S_{\text{accident}}$**: Normalized weighted accident frequency (`SUM(severity_weight) / max_corridor_weight * 100`).
- **$C_{\text{congestion}}$**: Mean congestion score during the target window (`0–100`).
- **$V_{\text{trend}}$**: 14-day rolling incident growth rate normalized to `0–100` (`>50` indicates rising trend `↑`, `<50` indicates declining trend `↓`).

### Targeted Intervention Decision Matrix
- **Risk Score 80–100 (Critical Red):** Deploy Traffic Enforcement Officers + Dynamic Signal Timing Override during `07:00–09:00` and `16:00–19:00`.
- **Risk Score 65–79 (High Orange):** Deploy Variable Message Signs (VMS Boards) + Automated Speed/Red-Light Camera audit.
- **Risk Score < 65 (Moderate/Low):** Routine automated monitoring.

---

## 3. Required Analytical SQL Queries (`sql/analytical_queries.sql`)
1. `q1_congestion_by_borough.sql`: Average congestion score and peak-hour delta grouped by borough.
2. `q2_weekly_congestion_matrix.sql`: 7×24 pivot matrix (`day_of_week` × `hour_of_day`) of mean congestion scores.
3. `q3_highest_risk_corridors.sql`: Top 10 corridors ranked by `Risk_Score`, total incident count, and 7-day trend direction (`UP`/`DOWN`).
4. `q4_targeted_intervention_windows.sql`: Exact `(corridor_name, day_of_week, hour_of_day)` pairs exceeding `Risk_Score >= 75` with recommended resource allocation.
5. `q5_resource_deployment_impact.sql`: Daily time-series of deployed Officers, Signal Units, and VMS Boards correlated with incident reduction.