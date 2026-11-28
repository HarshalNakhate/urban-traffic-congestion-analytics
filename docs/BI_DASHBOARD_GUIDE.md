# Power BI & Tableau BI Dashboard Guide

This guide explains how to connect the normalized star-schema exports in `exports/bi_ready/` to **Microsoft Power BI Desktop** and **Tableau Desktop / Public**, including copy-paste DAX measures and calculated fields for the **Composite Intervention Risk Index**.

---

## 1. Star-Schema Data Model (`exports/bi_ready/`)

| File | Table Role | Grain | Primary / Foreign Keys |
| :--- | :--- | :--- | :--- |
| `dim_locations.csv` | Dimension | 1 row per monitored corridor | `location_id` (PK) |
| `fact_traffic.csv` | Fact | Hourly traffic telemetry | `record_id` (PK), `location_id` (FK) |
| `fact_accidents.csv` | Fact | Individual crash events | `accident_id` (PK), `location_id` (FK) |
| `fact_deployments.csv` | Fact | Daily safety resource assignments | `deployment_id` (PK), `location_id` (FK) |

### Recommended Relationships (1-to-Many, Single Cross-Filter)
- `dim_locations[location_id]` (1) $\rightarrow$ `fact_traffic[location_id]` (*)
- `dim_locations[location_id]` (1) $\rightarrow$ `fact_accidents[location_id]` (*)
- `dim_locations[location_id]` (1) $\rightarrow$ `fact_deployments[location_id]` (*)

Create a shared **Date Table** (`Dim_Date = CALENDARAUTO()`) and link `Dim_Date[Date]` to `fact_traffic[date_key]`, `fact_accidents[date_key]`, and `fact_deployments[deployment_date]`.

---

## 2. Power BI Setup & DAX Measures

### Step-by-Step Setup (Power BI Desktop)
1. Open **Power BI Desktop** $\rightarrow$ **Get Data** $\rightarrow$ **Text/CSV**.
2. Load `dim_locations.csv`, `fact_traffic.csv`, `fact_accidents.csv`, and `fact_deployments.csv`.
3. In **Model View**, confirm `1:*` relationships on `location_id` between `dim_locations` and all three fact tables.
4. Create a new measure table (`_Measures`) and paste the DAX formulas below.

### Copy-Paste DAX Measures

```dax
-- 1. Average Congestion Score (0-100)
Avg Congestion Score =
AVERAGE(fact_traffic[congestion_score])

-- 2. Peak Hour Congestion % (7-9 AM and 4-7 PM vs All Hours)
Peak Hour Congestion =
CALCULATE(
    AVERAGE(fact_traffic[congestion_score]),
    fact_traffic[is_peak_hour] = 1
)

Peak Hour Congestion % =
DIVIDE(
    CALCULATE(SUM(fact_traffic[vehicle_count]), fact_traffic[is_peak_hour] = 1),
    SUM(fact_traffic[vehicle_count]),
    0
)

-- 3. Total Incidents & Month-over-Month (MoM) Incident Delta
Total Incidents =
COUNTROWS(fact_accidents)

MoM Incident Delta =
VAR CurrentMonthCount = [Total Incidents]
VAR PriorMonthCount =
    CALCULATE(
        [Total Incidents],
        DATEADD('Dim_Date'[Date], -1, MONTH)
    )
RETURN
    DIVIDE(CurrentMonthCount - PriorMonthCount, PriorMonthCount, 0)

-- 4. Severe & Fatal Crash Rate
Severe Fatal Rate % =
DIVIDE(
    CALCULATE(
        COUNTROWS(fact_accidents),
        fact_accidents[severity] IN {"Severe", "Fatal"}
    ),
    [Total Incidents],
    0
)

-- 5. Composite Intervention Risk Score (0-100)
-- Formula: MIN(100, 0.40 * S_accident + 0.35 * C_congestion + 0.25 * V_trend)
Risk Score =
VAR MaxDate = MAX(fact_accidents[date_key])
VAR CorridorWeight = SUM(fact_accidents[severity_weight])
VAR MaxCorridorWeight =
    MAXX(
        ALL(dim_locations[corridor_name]),
        CALCULATE(SUM(fact_accidents[severity_weight]))
    )
VAR S_Accident = DIVIDE(CorridorWeight, MaxCorridorWeight, 0) * 100
VAR C_Congestion = [Peak Hour Congestion]
VAR Recent14d =
    CALCULATE(
        SUM(fact_accidents[severity_weight]),
        DATESINPERIOD(fact_accidents[date_key], MaxDate, -14, DAY)
    )
VAR Prior14d =
    CALCULATE(
        SUM(fact_accidents[severity_weight]),
        DATESINPERIOD(fact_accidents[date_key], MaxDate - 14, -14, DAY)
    )
VAR GrowthRatio = DIVIDE(Recent14d - Prior14d, MAX(1, Prior14d), 0)
VAR V_Trend = MIN(100, MAX(0, 50 + 50 * GrowthRatio))
RETURN
    MIN(100, 0.40 * S_Accident + 0.35 * C_Congestion + 0.25 * V_Trend)

-- 6. Targeted Intervention Recommendation
Intervention Action =
SWITCH(
    TRUE(),
    [Risk Score] >= 80, "Deploy Traffic Officers + Dynamic Signal Override (7-9AM, 4-7PM)",
    [Risk Score] >= 65, "Deploy VMS Boards + Automated Camera Audit",
    "Routine Automated Monitoring"
)
```

### Recommended Visuals Layout in Power BI
- **Bar Chart:** `dim_locations[borough]` on X-axis, `[Avg Congestion Score]` on Y-axis (apply exact borough hex colors: Manhattan `#EF4444`, Brooklyn `#F97316`, Queens `#EAB308`, Bronx `#A855F7`, Staten Island `#38BDF8`).
- **Matrix (7×24 Heatmap):** `fact_traffic[day_of_week]` on Rows, `fact_traffic[hour_of_day]` on Columns, `[Avg Congestion Score]` in Values with Background Color Gradient (`#4D7C5B` $\rightarrow$ `#EAB308` $\rightarrow$ `#DC2626`).
- **Table:** `dim_locations[corridor_name]`, `dim_locations[borough]`, `[Risk Score]`, `[Total Incidents]`, `[MoM Incident Delta]`, `[Intervention Action]`.
- **Line Chart:** `fact_deployments[deployment_date]` on X-axis; `SUM(officers_assigned)`, `SUM(signal_units_active)`, `SUM(vms_boards_deployed)` on Y-axis.

---

## 3. Tableau Desktop / Public Setup

### Step-by-Step Setup
1. Open **Tableau** $\rightarrow$ **Connect** $\rightarrow$ **Text File** and select `exports/bi_ready/dim_locations.csv`.
2. Drag `fact_traffic.csv`, `fact_accidents.csv`, and `fact_deployments.csv` into the logical canvas and define **Relationships** matching `location_id = location_id`.
3. Create the calculated fields below in a new Worksheet.

### Tableau Calculated Fields

```text
// Peak Hour Flag
[Hour Of Day] IN (7, 8, 9, 16, 17, 18, 19)

// Peak Hour Congestion %
SUM(IF [Is Peak Hour] = 1 THEN [Vehicle Count] ELSE 0 END)
/ SUM([Vehicle Count])

// S_accident (Normalized Severity Weight)
(SUM([Severity Weight]) / WINDOW_MAX(SUM([Severity Weight]))) * 100

// V_trend (14-Day Rolling Growth Index 0-100)
MIN(100, MAX(0, 50 + 50 * (
  (SUM(IF [Date Key] >= DATEADD('day', -14, {MAX([Date Key])}) THEN [Severity Weight] ELSE 0 END)
   - SUM(IF [Date Key] >= DATEADD('day', -28, {MAX([Date Key])}) AND [Date Key] < DATEADD('day', -14, {MAX([Date Key])}) THEN [Severity Weight] ELSE 0 END))
  / MAX(1, SUM(IF [Date Key] >= DATEADD('day', -28, {MAX([Date Key])}) AND [Date Key] < DATEADD('day', -14, {MAX([Date Key])}) THEN [Severity Weight] ELSE 0 END))
)))

// Composite Risk Score (0-100)
MIN(100,
  0.40 * [S_accident] +
  0.35 * AVG(IF [Is Peak Hour] = 1 THEN [Congestion Score] END) +
  0.25 * [V_trend]
)
```

### Building the Tableau Views
1. **7×24 Congestion Matrix:** Drag `Hour Of Day` (Discrete) to **Columns**, `Day Of Week` to **Rows**, change Mark type to **Square**, drag `AVG(Congestion Score)` to **Color** using a custom diverging palette (`#4D7C5B` $\rightarrow$ `#EAB308` $\rightarrow$ `#DC2626`).
2. **Borough Map:** Double-click `Latitude` and `Longitude`, add `Corridor Name` to **Detail**, `[Composite Risk Score]` to **Color**, and `COUNT(Accident Id)` to **Size**.
3. **Deployment Trend:** Drag `Deployment Date` (Day) to **Columns** and `Measure Values` (`Officers Assigned`, `Signal Units Active`, `Vms Boards Deployed`) to **Rows** with `Measure Names` on **Color**.
