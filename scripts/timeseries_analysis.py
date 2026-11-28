"""
Time-Series Decomposition, Moving Averages, Anomaly Detection & Dashboard Payload Builder.

Reads traffic_volume, accidents, locations, and resource_deployments from
data/traffic_analytics.db, computes:
  - 7-day rolling averages & hourly congestion forecasts
  - Peak-hour anomaly detection (Z-score > 2.0)
  - Composite Intervention Risk Index (0-100) per corridor & per (corridor, hour)
Exports:
  - data/processed/hourly_forecasts.json
  - data/processed/dashboard_data.json
  - dashboard/src/data/dashboard_data.json
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "traffic_analytics.db"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DASHBOARD_DATA_DIR = ROOT_DIR / "dashboard" / "src" / "data"

DAY_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
PEAK_HOURS = {7, 8, 9, 16, 17, 18, 19}


def compute_hourly_forecasts_and_anomalies(traffic_df: pd.DataFrame) -> tuple[dict, list[dict]]:
    """Compute 7-day moving averages per corridor/hour and flag Z-score > 2.0 anomalies."""
    df = traffic_df.copy()
    df["timestamp_dt"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp_dt"].dt.date
    df = df.sort_values(["location_id", "hour_of_day", "timestamp_dt"])

    # 7-day rolling baseline (prior 7 days via shift(1)) per (location_id, hour_of_day)
    grouped = df.groupby(["location_id", "hour_of_day"])["congestion_score"]
    df["ma_7d"] = grouped.transform(lambda s: s.shift(1).rolling(window=7, min_periods=3).mean())
    df["std_7d"] = (
        grouped.transform(lambda s: s.shift(1).rolling(window=7, min_periods=3).std())
        .fillna(4.0)
        .clip(lower=2.5)
    )
    df["z_score"] = (df["congestion_score"] - df["ma_7d"]) / df["std_7d"]

    # Peak-hour anomalies (Z > 2.0)
    anomalies_df = df[(df["z_score"] > 2.0) & (df["hour_of_day"].isin(PEAK_HOURS))].copy()
    anomalies_df = anomalies_df.sort_values("z_score", ascending=False).head(30)

    anomalies = [
        {
            "timestamp": row["timestamp"],
            "location_id": int(row["location_id"]),
            "corridor_name": row["corridor_name"],
            "borough": row["borough"],
            "hour_of_day": int(row["hour_of_day"]),
            "congestion_score": round(float(row["congestion_score"]), 1),
            "ma_7d": round(float(row["ma_7d"]), 1),
            "z_score": round(float(row["z_score"]), 2),
        }
        for _, row in anomalies_df.iterrows()
    ]

    # Latest 7d MA per (corridor, hour) + forecast
    latest_per_hour = (
        df.groupby(["location_id", "corridor_name", "borough", "hour_of_day"])
        .agg(
            mean_congestion=("congestion_score", "mean"),
            latest_ma_7d=("ma_7d", "last"),
            std_congestion=("congestion_score", "std"),
            avg_vehicle_count=("vehicle_count", "mean"),
            avg_speed_mph=("avg_speed_mph", "mean"),
        )
        .reset_index()
    )

    corridor_forecasts = []
    for _, r in latest_per_hour.iterrows():
        forecast_score = float(np.clip(0.65 * r["latest_ma_7d"] + 0.35 * r["mean_congestion"], 0, 100))
        corridor_forecasts.append(
            {
                "location_id": int(r["location_id"]),
                "corridor_name": r["corridor_name"],
                "borough": r["borough"],
                "hour_of_day": int(r["hour_of_day"]),
                "is_peak_hour": int(r["hour_of_day"]) in PEAK_HOURS,
                "mean_congestion": round(float(r["mean_congestion"]), 2),
                "ma_7d": round(float(r["latest_ma_7d"]), 2),
                "forecast_next_24h": round(forecast_score, 2),
                "std_dev": round(float(r["std_congestion"]), 2),
                "avg_vehicle_count": int(round(float(r["avg_vehicle_count"]))),
                "avg_speed_mph": round(float(r["avg_speed_mph"]), 1),
            }
        )

    forecast_payload = {
        "generated_at": str(df["timestamp_dt"].max()),
        "model": "7-Day Rolling Moving Average + Peak-Hour Z-Score Anomaly Detector",
        "anomaly_threshold_z": 2.0,
        "anomalies_detected": len(anomalies),
        "anomalies": anomalies,
        "hourly_forecasts": corridor_forecasts,
    }
    return forecast_payload, anomalies


def compute_corridor_risk_scores(
    locations_df: pd.DataFrame,
    traffic_df: pd.DataFrame,
    accidents_df: pd.DataFrame,
) -> list[dict]:
    """
    Compute Composite Intervention Risk Index (0-100) for every corridor and
    hourly risk breakdown for the interactive Intervention Drawer.
    Risk_Score = min(100, 0.40 * S_accident + 0.35 * C_congestion + 0.25 * V_trend)
    """
    acc = accidents_df.copy()
    acc["timestamp_dt"] = pd.to_datetime(acc["timestamp"])
    acc["hour_of_day"] = acc["timestamp_dt"].dt.hour
    latest_ts = acc["timestamp_dt"].max()

    recent_14d_cut = latest_ts - pd.Timedelta(days=14)
    prior_14d_cut = latest_ts - pd.Timedelta(days=28)
    recent_30d_cut = latest_ts - pd.Timedelta(days=30)

    # Peak-window congestion provides realistic operational severity per corridor
    peak_cong = (
        traffic_df[traffic_df["hour_of_day"].isin(PEAK_HOURS)]
        .groupby("location_id")["congestion_score"]
        .mean()
        .to_dict()
    )
    overall_cong = traffic_df.groupby("location_id")["congestion_score"].mean().to_dict()

    # Accident severity weights across corridors
    corridor_weights = acc.groupby("location_id")["severity_weight"].sum().to_dict()
    max_weight = max(corridor_weights.values()) if corridor_weights else 1.0

    corridors_out = []
    for _, loc in locations_df.iterrows():
        loc_id = int(loc["location_id"])
        loc_acc = acc[acc["location_id"] == loc_id]

        total_weight = float(corridor_weights.get(loc_id, 0.0))
        s_accident = (total_weight / max_weight) * 100.0 if max_weight > 0 else 0.0
        c_congestion = float(peak_cong.get(loc_id, overall_cong.get(loc_id, 0.0)))

        recent_14d_w = float(loc_acc[loc_acc["timestamp_dt"] >= recent_14d_cut]["severity_weight"].sum())
        prior_14d_w = float(
            loc_acc[(loc_acc["timestamp_dt"] >= prior_14d_cut) & (loc_acc["timestamp_dt"] < recent_14d_cut)][
                "severity_weight"
            ].sum()
        )
        growth_ratio = (recent_14d_w - prior_14d_w) / max(1.0, prior_14d_w)
        v_trend = float(np.clip(50.0 + 50.0 * growth_ratio, 0.0, 100.0))
        trend_dir = "UP" if recent_14d_w >= prior_14d_w else "DOWN"

        risk_score = float(np.clip(0.40 * s_accident + 0.35 * c_congestion + 0.25 * v_trend, 0.0, 100.0))

        # Hourly breakdown for this corridor
        loc_traffic = traffic_df[traffic_df["location_id"] == loc_id]
        hourly_cong_map = loc_traffic.groupby("hour_of_day")["congestion_score"].mean().to_dict()
        hourly_acc_w = loc_acc.groupby("hour_of_day")["severity_weight"].sum().to_dict()
        max_hr_w = max(hourly_acc_w.values()) if hourly_acc_w else 1.0

        hourly_risk = []
        for h in range(24):
            hc = float(hourly_cong_map.get(h, 0.0))
            hs = (float(hourly_acc_w.get(h, 0.0)) / max_hr_w) * 100.0 if max_hr_w > 0 else 0.0
            hr_score = float(np.clip(0.40 * hs + 0.35 * hc + 0.25 * v_trend, 0.0, 100.0))
            hourly_risk.append(
                {
                    "hour": h,
                    "congestion": round(hc, 1),
                    "incidents": int((loc_acc["hour_of_day"] == h).sum()),
                    "risk_score": round(hr_score, 1),
                }
            )

        incidents_30d = int((loc_acc["timestamp_dt"] >= recent_30d_cut).sum())
        sev_counts = loc_acc["severity"].value_counts().to_dict()
        top_factor = loc_acc["contributing_factor"].mode().iloc[0] if not loc_acc.empty else "Speeding"

        if risk_score >= 80:
            tier = "Critical"
            intervention = "Deploy Traffic Enforcement Officers + Dynamic Signal Timing Override (07:00-09:00, 16:00-19:00)"
            rec_officers, rec_signals, rec_vms = 3, 2, 2
        elif risk_score >= 65:
            tier = "High"
            intervention = "Deploy Variable Message Signs (VMS Boards) + Automated Speed/Red-Light Camera Audit"
            rec_officers, rec_signals, rec_vms = 1, 1, 2
        else:
            tier = "Moderate"
            intervention = "Routine automated monitoring and quarterly signal timing verification"
            rec_officers, rec_signals, rec_vms = 0, 1, 0

        corridors_out.append(
            {
                "location_id": loc_id,
                "corridor_name": loc["corridor_name"],
                "borough": loc["borough"],
                "road_type": loc["road_type"],
                "speed_limit_mph": int(loc["speed_limit_mph"]),
                "lanes": int(loc["lanes"]),
                "latitude": float(loc["latitude"]),
                "longitude": float(loc["longitude"]),
                "risk_score": round(risk_score, 1),
                "risk_tier": tier,
                "s_accident": round(s_accident, 1),
                "c_congestion": round(c_congestion, 1),
                "overall_congestion": round(float(overall_cong.get(loc_id, 0.0)), 1),
                "v_trend": round(v_trend, 1),
                "trend": trend_dir,
                "incidents_total": int(len(loc_acc)),
                "incidents_30d": incidents_30d,
                "casualties_total": int(loc_acc["casualties"].sum()),
                "severity_breakdown": {
                    "Minor": int(sev_counts.get("Minor", 0)),
                    "Moderate": int(sev_counts.get("Moderate", 0)),
                    "Severe": int(sev_counts.get("Severe", 0)),
                    "Fatal": int(sev_counts.get("Fatal", 0)),
                },
                "top_contributing_factor": str(top_factor),
                "recommended_intervention": intervention,
                "recommended_resources": {
                    "officers": rec_officers,
                    "signal_units": rec_signals,
                    "vms_boards": rec_vms,
                },
                "hourly_risk": hourly_risk,
            }
        )

    corridors_out.sort(key=lambda x: x["risk_score"], reverse=True)
    return corridors_out


def build_dashboard_payload(
    locations_df: pd.DataFrame,
    traffic_df: pd.DataFrame,
    accidents_df: pd.DataFrame,
    deployments_df: pd.DataFrame,
    anomalies: list[dict],
) -> dict:
    """Assemble full analytical payload for the dark-mode React Command Center."""
    traffic_df = traffic_df.copy()
    traffic_df["date"] = traffic_df["timestamp"].str.slice(0, 10)
    dates_sorted = sorted(traffic_df["date"].unique())
    today_date = dates_sorted[-1]
    yesterday_date = dates_sorted[-2] if len(dates_sorted) >= 2 else dates_sorted[-1]

    # 1. 24-Hour Timeline (Today vs Yesterday, plus per-borough slices)
    today_df = traffic_df[traffic_df["date"] == today_date]
    yest_df = traffic_df[traffic_df["date"] == yesterday_date]

    timeline_24h = []
    for h in range(24):
        t_h = today_df[today_df["hour_of_day"] == h]
        y_h = yest_df[yest_df["hour_of_day"] == h]
        by_borough_today = t_h.groupby("borough")["congestion_score"].mean().round(1).to_dict()
        by_borough_yest = y_h.groupby("borough")["congestion_score"].mean().round(1).to_dict()
        timeline_24h.append(
            {
                "hour": h,
                "label": f"{12 if h % 12 == 0 else h % 12}{'AM' if h < 12 else 'PM'}",
                "today": round(float(t_h["congestion_score"].mean()), 1),
                "yesterday": round(float(y_h["congestion_score"].mean()), 1),
                "today_by_borough": by_borough_today,
                "yesterday_by_borough": by_borough_yest,
            }
        )

    # 2. Congestion by Borough (overall + hourly profile for interactive timeline scrub)
    borough_order = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
    borough_colors = {
        "Manhattan": "#EF4444",
        "Brooklyn": "#F97316",
        "Queens": "#EAB308",
        "Bronx": "#A855F7",
        "Staten Island": "#38BDF8",
    }
    borough_congestion = []
    for b in borough_order:
        b_df = traffic_df[traffic_df["borough"] == b]
        b_peak = b_df[b_df["hour_of_day"].isin(PEAK_HOURS)]["congestion_score"].mean()
        b_offpeak = b_df[~b_df["hour_of_day"].isin(PEAK_HOURS)]["congestion_score"].mean()
        hourly_avg = b_df.groupby("hour_of_day")["congestion_score"].mean().round(1).to_dict()
        borough_congestion.append(
            {
                "borough": b,
                "color": borough_colors[b],
                "avg_congestion": round(float(b_df["congestion_score"].mean()), 1),
                "peak_congestion": round(float(b_peak), 1),
                "offpeak_congestion": round(float(b_offpeak), 1),
                "peak_delta": round(float(b_peak - b_offpeak), 1),
                "avg_speed_mph": round(float(b_df["avg_speed_mph"].mean()), 1),
                "hourly_avg": {str(int(k)): float(v) for k, v in hourly_avg.items()},
            }
        )

    # 3. Weekly Congestion Heatmap (7 x 24) - overall and per borough
    def build_matrix(df_slice: pd.DataFrame) -> list[dict]:
        pivot = (
            df_slice.groupby(["day_of_week", "hour_of_day"])["congestion_score"]
            .mean()
            .unstack(fill_value=0.0)
        )
        rows = []
        for dow in DAY_ORDER:
            if dow in pivot.index:
                hours_vals = [round(float(pivot.loc[dow].get(h, 0.0)), 1) for h in range(24)]
            else:
                hours_vals = [0.0] * 24
            rows.append({"day": dow, "hours": hours_vals})
        return rows

    weekly_heatmap = {
        "All": build_matrix(traffic_df),
        **{b: build_matrix(traffic_df[traffic_df["borough"] == b]) for b in borough_order},
    }

    # 4. Highest Risk Corridors
    corridors = compute_corridor_risk_scores(locations_df, traffic_df, accidents_df)

    # 5. Resource Deployment History (last 14 days for crisp multi-line chart + full 30 days)
    acc_daily = (
        accidents_df.assign(date=accidents_df["timestamp"].str.slice(0, 10))
        .groupby("date")
        .size()
        .to_dict()
    )
    dep_daily = (
        deployments_df.groupby("deployment_date")
        .agg(
            officers=("officers_assigned", "sum"),
            signal_units=("signal_units_active", "sum"),
            vms_boards=("vms_boards_deployed", "sum"),
            avg_risk_delta=("post_intervention_risk_delta", "mean"),
        )
        .reset_index()
        .sort_values("deployment_date")
    )
    dep_tail = dep_daily.tail(14)
    resource_history = []
    for _, r in dep_tail.iterrows():
        dt = pd.to_datetime(r["deployment_date"])
        resource_history.append(
            {
                "date": r["deployment_date"],
                "label": f"{dt.month}/{dt.day}",
                "officers": int(r["officers"]),
                "signal_units": int(r["signal_units"]),
                "vms_boards": int(r["vms_boards"]),
                "daily_incidents": int(acc_daily.get(r["deployment_date"], 0)),
                "avg_risk_delta": round(float(r["avg_risk_delta"]), 2),
            }
        )

    # Also build per-borough deployment history
    dep_with_b = deployments_df.merge(locations_df[["location_id", "borough"]], on="location_id", how="left")
    resource_by_borough = {}
    for b in borough_order:
        sub = (
            dep_with_b[dep_with_b["borough"] == b]
            .groupby("deployment_date")
            .agg(
                officers=("officers_assigned", "sum"),
                signal_units=("signal_units_active", "sum"),
                vms_boards=("vms_boards_deployed", "sum"),
            )
            .reset_index()
            .sort_values("deployment_date")
        )
        # Reindex to match the same 14 dates
        sub_map = sub.set_index("deployment_date").to_dict(orient="index")
        b_rows = []
        for item in resource_history:
            vals = sub_map.get(item["date"], {"officers": 0, "signal_units": 0, "vms_boards": 0})
            b_rows.append(
                {
                    "date": item["date"],
                    "label": item["label"],
                    "officers": int(vals["officers"]),
                    "signal_units": int(vals["signal_units"]),
                    "vms_boards": int(vals["vms_boards"]),
                }
            )
        resource_by_borough[b] = b_rows

    severe_fatal = int(accidents_df["severity"].isin(["Severe", "Fatal"]).sum())
    total_acc = int(len(accidents_df))

    return {
        "metadata": {
            "today_date": today_date,
            "yesterday_date": yesterday_date,
            "date_range_start": dates_sorted[0],
            "date_range_end": dates_sorted[-1],
            "total_traffic_records": int(len(traffic_df)),
            "total_incidents": total_acc,
            "severe_fatal_rate_pct": round((severe_fatal / max(1, total_acc)) * 100.0, 1),
            "avg_citywide_congestion": round(float(traffic_df["congestion_score"].mean()), 1),
            "top_risk_corridor": corridors[0]["corridor_name"] if corridors else "N/A",
            "anomalies_count": len(anomalies),
        },
        "timeline_24h": timeline_24h,
        "borough_congestion": borough_congestion,
        "weekly_heatmap": weekly_heatmap,
        "corridors": corridors,
        "resource_history": {
            "All": resource_history,
            **resource_by_borough,
        },
        "anomalies": anomalies[:15],
    }


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA_DIR.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        locations_df = pd.read_sql_query("SELECT * FROM locations", conn)
        traffic_df = pd.read_sql_query(
            """
            SELECT tv.*, l.borough, l.corridor_name
            FROM traffic_volume tv
            JOIN locations l ON tv.location_id = l.location_id
            """,
            conn,
        )
        accidents_df = pd.read_sql_query("SELECT * FROM accidents", conn)
        deployments_df = pd.read_sql_query("SELECT * FROM resource_deployments", conn)

    forecast_payload, anomalies = compute_hourly_forecasts_and_anomalies(traffic_df)
    dashboard_payload = build_dashboard_payload(
        locations_df, traffic_df, accidents_df, deployments_df, anomalies
    )

    forecasts_path = PROCESSED_DIR / "hourly_forecasts.json"
    forecasts_path.write_text(json.dumps(forecast_payload, indent=2), encoding="utf-8")

    dash_proc_path = PROCESSED_DIR / "dashboard_data.json"
    dash_ui_path = DASHBOARD_DATA_DIR / "dashboard_data.json"
    dash_json = json.dumps(dashboard_payload, indent=2)
    dash_proc_path.write_text(dash_json, encoding="utf-8")
    dash_ui_path.write_text(dash_json, encoding="utf-8")

    print(f"[timeseries_analysis] Wrote {forecasts_path}")
    print(f"[timeseries_analysis] Wrote {dash_proc_path} & {dash_ui_path}")
    print(f"  - Peak-hour anomalies (Z > 2.0): {len(anomalies)}")
    print("  - Top 5 Risk Corridors:")
    for c in dashboard_payload["corridors"][:5]:
        print(
            f"    #{dashboard_payload['corridors'].index(c)+1} {c['corridor_name']} ({c['borough']}): "
            f"Risk={c['risk_score']} | 30d Inc={c['incidents_30d']} | Trend={c['trend']}"
        )


if __name__ == "__main__":
    main()
