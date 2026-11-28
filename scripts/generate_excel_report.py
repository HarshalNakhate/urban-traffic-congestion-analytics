"""
Automated Monthly Traffic & Safety Excel Report Generator (openpyxl).

Reads data/traffic_analytics.db and data/processed/dashboard_data.json to produce
reports/Monthly_Traffic_Safety_Report.xlsx with 4 styled sheets:
  1. Executive_Summary       (KPI cards + Borough summary + Native BarChart)
  2. Corridor_Risk_Ranking   (Full risk table + Red/Amber/Green conditional formatting)
  3. Hourly_Congestion_Matrix (7x24 heatmap + 3-color scale + Weekday vs Weekend LineChart)
  4. Intervention_Action_Plan (Prioritized Risk_Score >= 75 deployment schedule)
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import numpy as np
import openpyxl
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "traffic_analytics.db"
DASH_JSON_PATH = ROOT_DIR / "data" / "processed" / "dashboard_data.json"
REPORT_PATH = ROOT_DIR / "reports" / "Monthly_Traffic_Safety_Report.xlsx"

# Styling palette
DARK_NAVY = "131722"
SLATE_HEADER = "1E293B"
ACCENT_BLUE = "38BDF8"
LIGHT_BG = "F8FAFC"
BORDER_GRAY = "CBD5E1"
RED_FILL = PatternFill("solid", fgColor="FEE2E2")
RED_FONT = Font(color="991B1B", bold=True)
ORANGE_FILL = PatternFill("solid", fgColor="FFEDD5")
ORANGE_FONT = Font(color="9A3412", bold=True)
GREEN_FILL = PatternFill("solid", fgColor="DCFCE7")
GREEN_FONT = Font(color="166534", bold=True)

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_GRAY),
    right=Side(style="thin", color=BORDER_GRAY),
    top=Side(style="thin", color=BORDER_GRAY),
    bottom=Side(style="thin", color=BORDER_GRAY),
)


def auto_fit_columns(ws: openpyxl.worksheet.worksheet.Worksheet, min_width: int = 10, max_width: int = 48) -> None:
    """Auto-fit column widths based on cell string lengths."""
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        longest = 0
        for cell in col:
            val = "" if cell.value is None else str(cell.value)
            # Ignore long banner cells in row 1-2
            if cell.row <= 2:
                continue
            longest = max(longest, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, longest + 4))


def style_header_row(ws: openpyxl.worksheet.worksheet.Worksheet, row_idx: int, max_col: int) -> None:
    """Apply consistent dark header styling."""
    fill = PatternFill("solid", fgColor=SLATE_HEADER)
    font = Font(color="FFFFFF", bold=True, size=11)
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 26


def build_executive_summary(wb: openpyxl.Workbook, dash: dict, deployments_df: pd.DataFrame) -> None:
    """Tab 1: KPI cards, Borough Congestion table, and Native BarChart."""
    ws = wb.active
    ws.title = "Executive_Summary"
    ws.views.sheetView[0].showGridLines = True

    meta = dash["metadata"]
    ws.merge_cells("A1:G1")
    ws["A1"] = "URBAN TRAFFIC CONGESTION & ACCIDENT HOTSPOT ANALYTICS — MONTHLY EXECUTIVE REPORT"
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=14)
    ws["A1"].fill = PatternFill("solid", fgColor=DARK_NAVY)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 34

    ws.merge_cells("A2:G2")
    ws["A2"] = (
        f"Reporting Window: {meta['date_range_start']} to {meta['date_range_end']} | "
        f"Latest Snapshot: {meta['today_date']} | Records Analyzed: {meta['total_traffic_records']:,}"
    )
    ws["A2"].font = Font(color="475569", italic=True, size=10)
    ws.row_dimensions[2].height = 20

    # KPI Cards across rows 4-5
    total_units_30d = int(
        deployments_df.tail(14 * 8)[["officers_assigned", "signal_units_active", "vms_boards_deployed"]].sum().sum()
    )
    kpis = [
        ("Total Incidents (12M)", meta["total_incidents"], "#,##0"),
        ("Avg Congestion Index", meta["avg_citywide_congestion"], "0.0"),
        ("Severe / Fatal Rate", meta["severe_fatal_rate_pct"] / 100.0, "0.0%"),
        ("Top Risk Corridor", meta["top_risk_corridor"], "@"),
        ("Peak Anomalies (Z>2)", meta["anomalies_count"], "#,##0"),
        ("Active Unit-Days (Recent)", total_units_30d, "#,##0"),
    ]
    for idx, (label, val, num_fmt) in enumerate(kpis, start=1):
        lbl_cell = ws.cell(row=4, column=idx, value=label)
        lbl_cell.font = Font(color="FFFFFF", bold=True, size=10)
        lbl_cell.fill = PatternFill("solid", fgColor="334155")
        lbl_cell.alignment = Alignment(horizontal="center", vertical="center")
        lbl_cell.border = THIN_BORDER

        val_cell = ws.cell(row=5, column=idx, value=val)
        val_cell.font = Font(color="0F172A", bold=True, size=14)
        val_cell.fill = PatternFill("solid", fgColor="E2E8F0")
        val_cell.alignment = Alignment(horizontal="center", vertical="center")
        val_cell.number_format = num_fmt
        val_cell.border = THIN_BORDER
    ws.row_dimensions[4].height = 22
    ws.row_dimensions[5].height = 30

    # Borough summary table starting at row 8
    headers = [
        "Borough",
        "Avg Congestion",
        "Peak Congestion (7-9AM, 4-7PM)",
        "Off-Peak Congestion",
        "Peak Hour Delta",
        "Avg Speed (mph)",
    ]
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=8, column=col_idx, value=h)
    style_header_row(ws, 8, len(headers))

    for r_offset, b in enumerate(dash["borough_congestion"], start=9):
        vals = [
            b["borough"],
            b["avg_congestion"],
            b["peak_congestion"],
            b["offpeak_congestion"],
            b["peak_delta"],
            b["avg_speed_mph"],
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=r_offset, column=c_idx, value=val)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="left" if c_idx == 1 else "right", vertical="center")
            if c_idx > 1:
                cell.number_format = "0.0"

    # Native BarChart comparing Avg vs Peak Congestion by Borough
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.grouping = "clustered"
    chart.title = "Congestion Score by NYC Borough (Overall vs Peak Windows)"
    chart.y_axis.title = "Congestion Index (0-100)"
    chart.x_axis.title = "Borough"
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 100

    data_ref = Reference(ws, min_col=2, max_col=3, min_row=8, max_row=13)
    cats_ref = Reference(ws, min_col=1, min_row=9, max_row=13)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.width = 18
    chart.height = 10
    ws.add_chart(chart, "A16")

    auto_fit_columns(ws, min_width=16)


def build_corridor_risk_ranking(wb: openpyxl.Workbook, dash: dict) -> None:
    """Tab 2: Corridor Risk Ranking with conditional formatting."""
    ws = wb.create_sheet("Corridor_Risk_Ranking")
    ws.freeze_panes = "A4"

    ws.merge_cells("A1:K1")
    ws["A1"] = "CORRIDOR COMPOSITE RISK RANKING & TARGETED INTERVENTIONS"
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=13)
    ws["A1"].fill = PatternFill("solid", fgColor=DARK_NAVY)
    ws.row_dimensions[1].height = 30

    headers = [
        "Rank",
        "Corridor",
        "Borough",
        "Road Type",
        "Risk Score",
        "Risk Tier",
        "Incidents (30d)",
        "Incidents (12M)",
        "Peak Congestion",
        "14d Trend",
        "Recommended Intervention",
    ]
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=3, column=col_idx, value=h)
    style_header_row(ws, 3, len(headers))

    corridors = dash["corridors"]
    for idx, c in enumerate(corridors, start=1):
        row = idx + 3
        vals = [
            idx,
            c["corridor_name"],
            c["borough"],
            c["road_type"],
            c["risk_score"],
            c["risk_tier"],
            c["incidents_30d"],
            c["incidents_total"],
            c["c_congestion"],
            "↑ Rising" if c["trend"] == "UP" else "↓ Declining",
            c["recommended_intervention"],
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=row, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if col_idx in (1, 6, 10):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx in (5, 7, 8, 9):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")
            if col_idx in (5, 9):
                cell.number_format = "0.0"
            elif col_idx in (7, 8):
                cell.number_format = "#,##0"

        trend_cell = ws.cell(row=row, column=10)
        trend_cell.font = RED_FONT if c["trend"] == "UP" else GREEN_FONT

    max_row = len(corridors) + 3
    score_range = f"E4:E{max_row}"
    ws.conditional_formatting.add(
        score_range, CellIsRule(operator="greaterThanOrEqual", formula=["80"], fill=RED_FILL, font=RED_FONT)
    )
    ws.conditional_formatting.add(
        score_range, CellIsRule(operator="between", formula=["65", "79.99"], fill=ORANGE_FILL, font=ORANGE_FONT)
    )
    ws.conditional_formatting.add(
        score_range, CellIsRule(operator="lessThan", formula=["65"], fill=GREEN_FILL, font=GREEN_FONT)
    )

    auto_fit_columns(ws, min_width=12, max_width=58)


def build_hourly_congestion_matrix(wb: openpyxl.Workbook, dash: dict) -> None:
    """Tab 3: 7x24 Hourly Congestion Heatmap with 3-Color Scale & LineChart."""
    ws = wb.create_sheet("Hourly_Congestion_Matrix")
    ws.freeze_panes = "B4"

    ws.merge_cells("A1:Z1")
    ws["A1"] = "WEEKLY CONGESTION HEATMAP MATRIX (DAY OF WEEK x HOUR OF DAY 0-23)"
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=13)
    ws["A1"].fill = PatternFill("solid", fgColor=DARK_NAVY)
    ws.row_dimensions[1].height = 30

    headers = ["Day"] + [f"{h:02d}:00" for h in range(24)] + ["Daily Avg"]
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=3, column=col_idx, value=h)
    style_header_row(ws, 3, len(headers))

    matrix = dash["weekly_heatmap"]["All"]
    for r_offset, row_data in enumerate(matrix, start=4):
        ws.cell(row=r_offset, column=1, value=row_data["day"]).font = Font(bold=True)
        ws.cell(row=r_offset, column=1).alignment = Alignment(horizontal="center")
        ws.cell(row=r_offset, column=1).border = THIN_BORDER

        for h_idx, val in enumerate(row_data["hours"], start=2):
            c = ws.cell(row=r_offset, column=h_idx, value=val)
            c.number_format = "0.0"
            c.alignment = Alignment(horizontal="right")
            c.border = THIN_BORDER

        avg_cell = ws.cell(row=r_offset, column=26, value=f"=AVERAGE(B{r_offset}:Y{r_offset})")
        avg_cell.number_format = "0.0"
        avg_cell.font = Font(bold=True)
        avg_cell.border = THIN_BORDER

    # 3-Color Scale Conditional Formatting across B4:Y10
    color_scale = ColorScaleRule(
        start_type="min",
        start_color="4D7C5B",
        mid_type="percentile",
        mid_value=50,
        mid_color="EAB308",
        end_type="max",
        end_color="DC2626",
    )
    ws.conditional_formatting.add("B4:Y10", color_scale)

    # LineChart comparing Monday, Friday, and Sunday hourly congestion profiles
    chart = LineChart()
    chart.title = "Hourly Congestion Curve (Mon vs Fri vs Sun)"
    chart.y_axis.title = "Congestion Index (0-100)"
    chart.x_axis.title = "Hour of Day"
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 100
    chart.width = 24
    chart.height = 11

    cats = Reference(ws, min_col=2, max_col=25, min_row=3, max_row=3)
    for r_idx in (4, 8, 10):  # Mon, Fri, Sun
        series_ref = Reference(ws, min_col=1, max_col=25, min_row=r_idx, max_row=r_idx)
        chart.add_data(series_ref, from_rows=True, titles_from_data=True)
    chart.set_categories(cats)
    ws.add_chart(chart, "A13")

    auto_fit_columns(ws, min_width=8)


def build_intervention_action_plan(wb: openpyxl.Workbook, conn: sqlite3.Connection) -> None:
    """Tab 4: Prioritized schedule of high-risk (corridor, day, hour) intervention windows."""
    ws = wb.create_sheet("Intervention_Action_Plan")
    ws.freeze_panes = "A4"

    ws.merge_cells("A1:I1")
    ws["A1"] = "HIGH-RISK INTERVENTION ACTION PLAN (WINDOWS WITH RISK SCORE >= 75)"
    ws["A1"].font = Font(color="FFFFFF", bold=True, size=13)
    ws["A1"].fill = PatternFill("solid", fgColor=DARK_NAVY)
    ws.row_dimensions[1].height = 30

    query = """
    WITH max_dt AS (SELECT MAX(timestamp) AS latest_ts FROM accidents),
    window_congestion AS (
        SELECT location_id, day_of_week, hour_of_day, AVG(congestion_score) AS mean_congestion
        FROM traffic_volume
        GROUP BY location_id, day_of_week, hour_of_day
    ),
    window_accidents AS (
        SELECT
            a.location_id,
            CASE CAST(strftime('%w', a.timestamp) AS INTEGER)
                WHEN 0 THEN 'Sun' WHEN 1 THEN 'Mon' WHEN 2 THEN 'Tue'
                WHEN 3 THEN 'Wed' WHEN 4 THEN 'Thu' WHEN 5 THEN 'Fri' WHEN 6 THEN 'Sat'
            END AS day_of_week,
            CAST(strftime('%H', a.timestamp) AS INTEGER) AS hour_of_day,
            SUM(a.severity_weight) AS window_weight,
            COUNT(*) AS window_incidents,
            SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS recent_14d,
            SUM(CASE WHEN a.timestamp >= datetime(m.latest_ts, '-28 days')
                      AND a.timestamp <  datetime(m.latest_ts, '-14 days') THEN a.severity_weight ELSE 0 END) AS prior_14d
        FROM accidents a CROSS JOIN max_dt m
        GROUP BY a.location_id, day_of_week, hour_of_day
    ),
    scored AS (
        SELECT
            l.corridor_name,
            l.borough,
            wc.day_of_week,
            wc.hour_of_day,
            COALESCE(wa.window_incidents, 0) AS incident_count,
            wc.mean_congestion AS c_congestion,
            MIN(100.0, (COALESCE(wa.window_weight, 0) * 100.0) / 12.0) AS s_accident,
            MIN(100.0, MAX(0.0, 50.0 + 50.0 * (
                (COALESCE(wa.recent_14d, 0) - COALESCE(wa.prior_14d, 0)) * 1.0 / MAX(1.0, COALESCE(wa.prior_14d, 1))
            ))) AS v_trend
        FROM window_congestion wc
        JOIN locations l ON wc.location_id = l.location_id
        LEFT JOIN window_accidents wa
            ON wc.location_id = wa.location_id AND wc.day_of_week = wa.day_of_week AND wc.hour_of_day = wa.hour_of_day
    )
    SELECT
        corridor_name,
        borough,
        day_of_week,
        hour_of_day,
        incident_count,
        ROUND(c_congestion, 1) AS mean_congestion,
        ROUND(MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend), 1) AS risk_score
    FROM scored
    WHERE MIN(100.0, 0.40 * COALESCE(s_accident, 0) + 0.35 * c_congestion + 0.25 * v_trend) >= 75
    ORDER BY risk_score DESC, hour_of_day ASC
    LIMIT 60;
    """
    plan_df = pd.read_sql_query(query, conn)

    headers = [
        "Priority",
        "Corridor",
        "Borough",
        "Day",
        "Hour Window",
        "Incidents",
        "Mean Congestion",
        "Risk Score",
        "Deployment Action",
    ]
    for col_idx, h in enumerate(headers, start=1):
        ws.cell(row=3, column=col_idx, value=h)
    style_header_row(ws, 3, len(headers))

    for idx, r in plan_df.iterrows():
        row_num = idx + 4
        hr = int(r["hour_of_day"])
        window_str = f"{hr:02d}:00 - {(hr + 1) % 24:02d}:00"
        score = float(r["risk_score"])
        action = (
            "Deploy Enforcement Officers + Dynamic Signal Override"
            if score >= 80
            else "Deploy VMS Boards + Automated Camera Audit"
        )
        vals = [
            "CRITICAL" if score >= 80 else "HIGH",
            r["corridor_name"],
            r["borough"],
            r["day_of_week"],
            window_str,
            int(r["incident_count"]),
            float(r["mean_congestion"]),
            score,
            action,
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=row_num, column=col_idx, value=val)
            cell.border = THIN_BORDER
            if col_idx in (1, 4, 5):
                cell.alignment = Alignment(horizontal="center")
            elif col_idx in (6, 7, 8):
                cell.alignment = Alignment(horizontal="right")
            else:
                cell.alignment = Alignment(horizontal="left")
            if col_idx in (7, 8):
                cell.number_format = "0.0"

        prio_cell = ws.cell(row=row_num, column=1)
        if score >= 80:
            prio_cell.fill = RED_FILL
            prio_cell.font = RED_FONT
        else:
            prio_cell.fill = ORANGE_FILL
            prio_cell.font = ORANGE_FONT

    auto_fit_columns(ws, min_width=11, max_width=52)


def main() -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    dash = json.loads(DASH_JSON_PATH.read_text(encoding="utf-8"))

    with sqlite3.connect(DB_PATH) as conn:
        deployments_df = pd.read_sql_query("SELECT * FROM resource_deployments", conn)
        wb = openpyxl.Workbook()
        build_executive_summary(wb, dash, deployments_df)
        build_corridor_risk_ranking(wb, dash)
        build_hourly_congestion_matrix(wb, dash)
        build_intervention_action_plan(wb, conn)

    wb.save(REPORT_PATH)
    print(f"[generate_excel_report] Saved workbook to {REPORT_PATH} ({REPORT_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
