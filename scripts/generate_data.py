"""
Synthetic Urban Traffic Congestion, Accident & Resource Deployment Generator.

Generates 12 months (365 days) of hourly traffic volume records, realistic crash
logs with NYC corridor intersection coordinates, and daily safety resource
deployments across 10 monitored NYC corridors spanning all 5 boroughs.

Outputs raw CSVs to data/raw/:
  - locations.csv
  - traffic_volume.csv
  - accidents.csv
  - accidents_geo.csv (includes corridor intersection lat/lon for DBSCAN clustering)
  - resource_deployments.csv
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

# Deterministic seed for reproducible analytics & BI exports
RNG = np.random.default_rng(42)

# End of 12-month window (aligned to whole hour)
END_DATE = datetime(2026, 11, 28, 23, 0, 0)
NUM_DAYS = 365
START_DATE = END_DATE - timedelta(days=NUM_DAYS - 1, hours=23)

# Monitored NYC corridors (IDs 1-10 match sql/seed_data.sql)
# Parameters: (id, borough, name, lat, lon, road_type, speed_limit, lanes,
#              base_congestion, base_volume, monthly_crash_rate, severe_bias, recent_trend_mult,
#              intersection_offsets)
CORRIDORS = [
    {
        "location_id": 1,
        "borough": "Brooklyn",
        "corridor_name": "Atlantic Ave",
        "latitude": 40.6844,
        "longitude": -73.9776,
        "road_type": "Arterial",
        "speed_limit_mph": 25,
        "lanes": 6,
        "base_congestion": 62.5,
        "base_volume": 1850,
        "annual_crashes": 275,
        "severity_probs": [0.38, 0.35, 0.21, 0.06],
        "recent_trend_mult": 1.38,  # Rising trend (UP)
        "intersections": [
            (40.6844, -73.9776, "Atlantic Ave & Flatbush Ave"),
            (40.6805, -73.9562, "Atlantic Ave & Nostrand Ave"),
            (40.6778, -73.9301, "Atlantic Ave & Utica Ave"),
            (40.6752, -73.8968, "Atlantic Ave & Pennsylvania Ave"),
        ],
    },
    {
        "location_id": 2,
        "borough": "Bronx",
        "corridor_name": "Grand Concourse",
        "latitude": 40.8266,
        "longitude": -73.9225,
        "road_type": "Boulevard",
        "speed_limit_mph": 25,
        "lanes": 6,
        "base_congestion": 65.5,
        "base_volume": 1680,
        "annual_crashes": 255,
        "severity_probs": [0.36, 0.34, 0.23, 0.07],
        "recent_trend_mult": 0.90,  # Declining trend (DOWN)
        "intersections": [
            (40.8266, -73.9225, "Grand Concourse & E 161st St"),
            (40.8442, -73.9142, "Grand Concourse & E Tremont Ave"),
            (40.8619, -73.8986, "Grand Concourse & Fordham Rd"),
            (40.8748, -73.8898, "Grand Concourse & Bedford Park Blvd"),
        ],
    },
    {
        "location_id": 3,
        "borough": "Queens",
        "corridor_name": "Queens Blvd",
        "latitude": 40.7336,
        "longitude": -73.8712,
        "road_type": "Boulevard",
        "speed_limit_mph": 25,
        "lanes": 8,
        "base_congestion": 63.0,
        "base_volume": 2100,
        "annual_crashes": 245,
        "severity_probs": [0.42, 0.34, 0.19, 0.05],
        "recent_trend_mult": 1.28,  # Rising trend (UP)
        "intersections": [
            (40.7437, -73.9219, "Queens Blvd & 43rd St"),
            (40.7368, -73.8832, "Queens Blvd & Broadway"),
            (40.7336, -73.8712, "Queens Blvd & Woodhaven Blvd"),
            (40.7212, -73.8443, "Queens Blvd & 71st Ave"),
        ],
    },
    {
        "location_id": 4,
        "borough": "Staten Island",
        "corridor_name": "Hylan Blvd",
        "latitude": 40.5754,
        "longitude": -74.1157,
        "road_type": "Boulevard",
        "speed_limit_mph": 35,
        "lanes": 4,
        "base_congestion": 46.5,
        "base_volume": 1150,
        "annual_crashes": 210,
        "severity_probs": [0.42, 0.34, 0.19, 0.05],
        "recent_trend_mult": 0.88,  # Declining trend (DOWN)
        "intersections": [
            (40.5964, -74.0872, "Hylan Blvd & Fingerboard Rd"),
            (40.5754, -74.1157, "Hylan Blvd & Midland Ave"),
            (40.5562, -74.1422, "Hylan Blvd & New Dorp Ln"),
            (40.5318, -74.1795, "Hylan Blvd & Richmond Ave"),
        ],
    },
    {
        "location_id": 5,
        "borough": "Queens",
        "corridor_name": "Northern Blvd",
        "latitude": 40.7556,
        "longitude": -73.8842,
        "road_type": "Arterial",
        "speed_limit_mph": 25,
        "lanes": 4,
        "base_congestion": 57.5,
        "base_volume": 1620,
        "annual_crashes": 185,
        "severity_probs": [0.49, 0.33, 0.15, 0.03],
        "recent_trend_mult": 1.24,  # Rising trend (UP)
        "intersections": [
            (40.7524, -73.9248, "Northern Blvd & Steinway St"),
            (40.7556, -73.8842, "Northern Blvd & 82nd St"),
            (40.7595, -73.8304, "Northern Blvd & Main St"),
            (40.7618, -73.7945, "Northern Blvd & Francis Lewis Blvd"),
        ],
    },
    {
        "location_id": 6,
        "borough": "Brooklyn",
        "corridor_name": "Flatbush Ave",
        "latitude": 40.6627,
        "longitude": -73.9619,
        "road_type": "Avenue",
        "speed_limit_mph": 25,
        "lanes": 4,
        "base_congestion": 60.5,
        "base_volume": 1590,
        "annual_crashes": 175,
        "severity_probs": [0.47, 0.33, 0.16, 0.04],
        "recent_trend_mult": 0.88,  # Declining trend (DOWN)
        "intersections": [
            (40.6889, -73.9806, "Flatbush Ave & Fulton St"),
            (40.6736, -73.9701, "Flatbush Ave & Grand Army Plaza"),
            (40.6627, -73.9619, "Flatbush Ave & Empire Blvd"),
            (40.6327, -73.9477, "Flatbush Ave & Nostrand Ave"),
        ],
    },
    {
        "location_id": 7,
        "borough": "Bronx",
        "corridor_name": "Fordham Rd",
        "latitude": 40.8615,
        "longitude": -73.8979,
        "road_type": "Arterial",
        "speed_limit_mph": 25,
        "lanes": 4,
        "base_congestion": 54.0,
        "base_volume": 1480,
        "annual_crashes": 158,
        "severity_probs": [0.51, 0.32, 0.15, 0.02],
        "recent_trend_mult": 1.22,  # Rising trend (UP)
        "intersections": [
            (40.8626, -73.9041, "W Fordham Rd & Jerome Ave"),
            (40.8615, -73.8979, "E Fordham Rd & Grand Concourse"),
            (40.8611, -73.8907, "E Fordham Rd & Webster Ave"),
            (40.8588, -73.8805, "E Fordham Rd & Southern Blvd"),
        ],
    },
    {
        "location_id": 8,
        "borough": "Manhattan",
        "corridor_name": "2nd Ave",
        "latitude": 40.7580,
        "longitude": -73.9673,
        "road_type": "Avenue",
        "speed_limit_mph": 25,
        "lanes": 5,
        "base_congestion": 64.0,
        "base_volume": 1740,
        "annual_crashes": 142,
        "severity_probs": [0.54, 0.31, 0.12, 0.03],
        "recent_trend_mult": 0.86,  # Declining trend (DOWN)
        "intersections": [
            (40.7318, -73.9862, "2nd Ave & E 14th St"),
            (40.7452, -73.9765, "2nd Ave & E 34th St"),
            (40.7580, -73.9673, "2nd Ave & E 55th St"),
            (40.7745, -73.9551, "2nd Ave & E 80th St"),
        ],
    },
    {
        "location_id": 9,
        "borough": "Manhattan",
        "corridor_name": "Canal St",
        "latitude": 40.7185,
        "longitude": -74.0001,
        "road_type": "Arterial",
        "speed_limit_mph": 25,
        "lanes": 4,
        "base_congestion": 71.0,
        "base_volume": 1920,
        "annual_crashes": 105,
        "severity_probs": [0.62, 0.28, 0.09, 0.01],
        "recent_trend_mult": 0.80,
        "intersections": [
            (40.7222, -74.0063, "Canal St & Varick St"),
            (40.7185, -74.0001, "Canal St & Broadway"),
            (40.7166, -73.9956, "Canal St & Bowery"),
        ],
    },
    {
        "location_id": 10,
        "borough": "Manhattan",
        "corridor_name": "FDR Drive",
        "latitude": 40.7465,
        "longitude": -73.9712,
        "road_type": "Highway",
        "speed_limit_mph": 40,
        "lanes": 6,
        "base_congestion": 68.5,
        "base_volume": 2650,
        "annual_crashes": 95,
        "severity_probs": [0.64, 0.27, 0.08, 0.01],
        "recent_trend_mult": 0.82,
        "intersections": [
            (40.7125, -73.9781, "FDR Dr & Williamsburg Br"),
            (40.7465, -73.9712, "FDR Dr & E 38th St"),
            (40.7795, -73.9432, "FDR Dr & E 92nd St"),
        ],
    },
]

# Hourly congestion curve (0..23): low overnight, twin peaks 7-9AM & 4-7PM
WEEKDAY_HOUR_PROFILE = np.array([
    0.26, 0.22, 0.20, 0.21, 0.27, 0.42,  # 00-05
    0.68, 1.18, 1.32, 1.16, 0.88, 0.84,  # 06-11
    0.88, 0.87, 0.92, 1.06, 1.28, 1.42,  # 12-17
    1.36, 1.18, 0.88, 0.68, 0.52, 0.36,  # 18-23
])

WEEKEND_HOUR_PROFILE = np.array([
    0.30, 0.25, 0.21, 0.19, 0.20, 0.25,  # 00-05
    0.35, 0.46, 0.58, 0.70, 0.82, 0.92,  # 06-11
    0.98, 1.02, 1.04, 1.02, 0.98, 0.94,  # 12-17
    0.88, 0.80, 0.70, 0.58, 0.48, 0.38,  # 18-23
])

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DAY_MULTIPLIERS = {
    0: 0.98,  # Mon
    1: 1.02,  # Tue
    2: 1.04,  # Wed
    3: 1.05,  # Thu
    4: 1.08,  # Fri
    5: 0.84,  # Sat
    6: 0.76,  # Sun
}

SEVERITY_LEVELS = ["Minor", "Moderate", "Severe", "Fatal"]
SEVERITY_WEIGHTS = {"Minor": 1, "Moderate": 3, "Severe": 7, "Fatal": 15}
WEATHER_CONDITIONS = ["Clear", "Rain", "Snow", "Fog"]
CONTRIBUTING_FACTORS = [
    "Speeding",
    "Distracted Driving",
    "Failure to Yield",
    "Signal Violation",
    "Weather",
]


def build_locations_df() -> pd.DataFrame:
    """Build normalized locations dimension DataFrame."""
    rows = [
        {
            "location_id": c["location_id"],
            "borough": c["borough"],
            "corridor_name": c["corridor_name"],
            "latitude": c["latitude"],
            "longitude": c["longitude"],
            "road_type": c["road_type"],
            "speed_limit_mph": c["speed_limit_mph"],
            "lanes": c["lanes"],
        }
        for c in CORRIDORS
    ]
    return pd.DataFrame(rows)


def generate_traffic_volume() -> pd.DataFrame:
    """Generate 365 days x 24 hours x 10 corridors = 87,600 traffic records."""
    timestamps = pd.date_range(start=START_DATE, end=END_DATE, freq="h")
    n_hours = len(timestamps)

    hours = timestamps.hour.to_numpy()
    dows = timestamps.dayofweek.to_numpy()
    months = timestamps.month.to_numpy()

    is_weekend = dows >= 5
    hour_mult = np.where(is_weekend, WEEKEND_HOUR_PROFILE[hours], WEEKDAY_HOUR_PROFILE[hours])
    dow_mult = np.array([DAY_MULTIPLIERS[d] for d in dows])
    # Subtle seasonal uplift in fall/holiday months (Sep-Dec) & spring (Apr-Jun)
    season_mult = 1.0 + 0.05 * np.sin((months - 3) * np.pi / 6.0)

    # Inject realistic traffic surge anomalies on specific days for Z-score > 2.0 detection
    anomaly_mask = np.zeros(n_hours, dtype=float)
    anomaly_days = [35, 68, 95, 132, 168, 204, 241, 279, 315, 348]
    for ad in anomaly_days:
        idx_start = ad * 24 + 8
        if idx_start + 2 < n_hours:
            anomaly_mask[idx_start : idx_start + 2] = 24.0
        idx_pm = ad * 24 + 17
        if idx_pm + 2 < n_hours:
            anomaly_mask[idx_pm : idx_pm + 2] = 24.0

    frames = []
    dow_labels = np.array([DAY_NAMES[d] for d in dows])
    ts_str = timestamps.strftime("%Y-%m-%d %H:%M:%S")

    for c in CORRIDORS:
        noise = RNG.normal(0.0, 4.2, size=n_hours)
        raw_cong = c["base_congestion"] * hour_mult * dow_mult * season_mult + noise + anomaly_mask
        congestion_score = np.clip(np.round(raw_cong, 2), 4.0, 99.5)

        # Vehicle count scales with congestion & lanes
        vol_noise = RNG.normal(1.0, 0.08, size=n_hours)
        vehicle_count = np.maximum(
            45,
            np.round(c["base_volume"] * (0.35 + 0.90 * (congestion_score / 100.0)) * vol_noise),
        ).astype(int)

        # Average speed drops inversely with congestion
        free_flow = c["speed_limit_mph"] * 1.08
        speed_noise = RNG.normal(0.0, 1.4, size=n_hours)
        avg_speed = np.clip(
            np.round(free_flow * (1.0 - 0.72 * (congestion_score / 100.0)) + speed_noise, 1),
            4.5,
            c["speed_limit_mph"] + 8.0,
        )

        frames.append(
            pd.DataFrame(
                {
                    "location_id": c["location_id"],
                    "timestamp": ts_str,
                    "hour_of_day": hours,
                    "day_of_week": dow_labels,
                    "vehicle_count": vehicle_count,
                    "avg_speed_mph": avg_speed,
                    "congestion_score": congestion_score,
                }
            )
        )

    df = pd.concat(frames, ignore_index=True)
    df.insert(0, "record_id", np.arange(1, len(df) + 1))
    return df


def generate_accidents() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate 12 months of crash logs weighted toward peak traffic hours & high-risk corridors.
    Returns (accidents_df_for_sql, accidents_geo_df_with_intersections).
    """
    records = []
    geo_records = []

    # Hour weights favor morning & evening rush hours
    hour_weights = WEEKDAY_HOUR_PROFILE / WEEKDAY_HOUR_PROFILE.sum()
    recent_cutoff_14d = END_DATE - timedelta(days=14)
    prior_cutoff_28d = END_DATE - timedelta(days=28)

    for c in CORRIDORS:
        n_crashes = c["annual_crashes"]
        # Split into baseline 337 days vs last 28 days so recent 14d trend reflects target direction
        recent_base = int(round(n_crashes * (28 / 365)))
        older_count = n_crashes - recent_base

        # Older 337 days
        older_days = RNG.integers(0, NUM_DAYS - 28, size=older_count)
        # Prior 14d (days 337..350) vs Recent 14d (days 351..364)
        prior_14d_n = max(4, int(round(recent_base * 0.5)))
        recent_14d_n = max(3, int(round(prior_14d_n * c["recent_trend_mult"])))

        prior_days = RNG.integers(NUM_DAYS - 28, NUM_DAYS - 14, size=prior_14d_n)
        recent_days = RNG.integers(NUM_DAYS - 14, NUM_DAYS, size=recent_14d_n)
        all_days = np.concatenate([older_days, prior_days, recent_days])

        for day_offset in all_days:
            hr = int(RNG.choice(np.arange(24), p=hour_weights))
            minute = int(RNG.integers(0, 60))
            second = int(RNG.integers(0, 60))
            ts = START_DATE.replace(hour=0, minute=0, second=0) + timedelta(
                days=int(day_offset), hours=hr, minutes=minute, seconds=second
            )

            month = ts.month
            if month in (12, 1, 2):
                weather = str(RNG.choice(WEATHER_CONDITIONS, p=[0.62, 0.16, 0.16, 0.06]))
            else:
                weather = str(RNG.choice(WEATHER_CONDITIONS, p=[0.74, 0.18, 0.01, 0.07]))

            severity = str(RNG.choice(SEVERITY_LEVELS, p=c["severity_probs"]))
            sev_weight = SEVERITY_WEIGHTS[severity]

            if severity == "Minor":
                casualties = int(RNG.choice([0, 1], p=[0.85, 0.15]))
            elif severity == "Moderate":
                casualties = int(RNG.choice([0, 1, 2], p=[0.30, 0.55, 0.15]))
            elif severity == "Severe":
                casualties = int(RNG.choice([1, 2, 3], p=[0.45, 0.40, 0.15]))
            else:
                casualties = int(RNG.choice([1, 2], p=[0.70, 0.30]))

            if weather in ("Rain", "Snow", "Fog"):
                factor = str(RNG.choice(CONTRIBUTING_FACTORS, p=[0.24, 0.22, 0.16, 0.12, 0.26]))
            else:
                factor = str(RNG.choice(CONTRIBUTING_FACTORS, p=[0.30, 0.28, 0.20, 0.18, 0.04]))

            # Assign to one of the corridor's real intersections with ~60m GPS jitter
            intersections = c["intersections"]
            weights = np.linspace(1.5, 0.8, len(intersections))
            weights /= weights.sum()
            idx = int(RNG.choice(len(intersections), p=weights))
            base_lat, base_lon, inter_name = intersections[idx]
            lat = round(base_lat + float(RNG.normal(0.0, 0.00055)), 6)
            lon = round(base_lon + float(RNG.normal(0.0, 0.00065)), 6)

            ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
            records.append(
                {
                    "location_id": c["location_id"],
                    "timestamp": ts_str,
                    "severity": severity,
                    "severity_weight": sev_weight,
                    "casualties": casualties,
                    "weather_condition": weather,
                    "contributing_factor": factor,
                }
            )
            geo_records.append(
                {
                    "location_id": c["location_id"],
                    "corridor_name": c["corridor_name"],
                    "borough": c["borough"],
                    "intersection": inter_name,
                    "latitude": lat,
                    "longitude": lon,
                    "timestamp": ts_str,
                    "severity": severity,
                    "severity_weight": sev_weight,
                    "casualties": casualties,
                    "weather_condition": weather,
                    "contributing_factor": factor,
                }
            )

    acc_df = pd.DataFrame(records).sort_values("timestamp").reset_index(drop=True)
    geo_df = pd.DataFrame(geo_records).sort_values("timestamp").reset_index(drop=True)

    acc_df.insert(0, "accident_id", np.arange(1, len(acc_df) + 1))
    geo_df.insert(0, "accident_id", np.arange(1, len(geo_df) + 1))

    # Sanity check variables kept explicit for readability
    _ = (recent_cutoff_14d, prior_cutoff_28d)
    return acc_df, geo_df


def generate_resource_deployments() -> pd.DataFrame:
    """
    Generate daily safety resource deployment records across corridors for the past 90 days.
    Values are calibrated so citywide daily totals fall cleanly within 0-8 active units
    per category for executive tracking while varying realistically by risk priority.
    """
    dep_days = 90
    dep_start = END_DATE.date() - timedelta(days=dep_days - 1)
    dates = [dep_start + timedelta(days=i) for i in range(dep_days)]

    rows = []
    dep_id = 1
    # Top high-risk corridors receive active deployments on rotating schedules
    for d in dates:
        is_weekday = d.weekday() < 5
        # Daily citywide budget: Officers 3-7, Signal Units 2-6, VMS Boards 1-5
        # Distributed across corridors based on priority
        for c in CORRIDORS:
            loc_id = c["location_id"]
            if loc_id in (1, 2, 3):  # Critical tier corridors
                officers = int(RNG.choice([0, 1, 2], p=[0.20, 0.55, 0.25] if is_weekday else [0.45, 0.45, 0.10]))
                signals = int(RNG.choice([0, 1, 2], p=[0.25, 0.55, 0.20] if is_weekday else [0.50, 0.40, 0.10]))
                vms = int(RNG.choice([0, 1], p=[0.35, 0.65]))
            elif loc_id in (4, 5, 6, 7):  # High tier corridors
                officers = int(RNG.choice([0, 1], p=[0.65, 0.35] if is_weekday else [0.80, 0.20]))
                signals = int(RNG.choice([0, 1], p=[0.70, 0.30]))
                vms = int(RNG.choice([0, 1], p=[0.60, 0.40]))
            else:  # Moderate tier corridors
                officers = int(RNG.choice([0, 1], p=[0.85, 0.15]))
                signals = int(RNG.choice([0, 1], p=[0.85, 0.15]))
                vms = int(RNG.choice([0, 1], p=[0.88, 0.12]))

            if officers + signals + vms == 0 and loc_id > 5:
                continue

            # Post-intervention risk delta: negative indicates risk reduction
            effect = -(0.8 * officers + 0.6 * signals + 0.4 * vms) + float(RNG.normal(0.0, 0.35))
            rows.append(
                {
                    "deployment_id": dep_id,
                    "deployment_date": d.strftime("%Y-%m-%d"),
                    "location_id": loc_id,
                    "officers_assigned": officers,
                    "signal_units_active": signals,
                    "vms_boards_deployed": vms,
                    "post_intervention_risk_delta": round(effect, 2),
                }
            )
            dep_id += 1

    return pd.DataFrame(rows)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    locations_df = build_locations_df()
    traffic_df = generate_traffic_volume()
    accidents_df, accidents_geo_df = generate_accidents()
    deployments_df = generate_resource_deployments()

    locations_df.to_csv(RAW_DIR / "locations.csv", index=False)
    traffic_df.to_csv(RAW_DIR / "traffic_volume.csv", index=False)
    accidents_df.to_csv(RAW_DIR / "accidents.csv", index=False)
    accidents_geo_df.to_csv(RAW_DIR / "accidents_geo.csv", index=False)
    deployments_df.to_csv(RAW_DIR / "resource_deployments.csv", index=False)

    print(f"[generate_data] Saved raw datasets to {RAW_DIR}")
    print(f"  - locations:            {len(locations_df):,} rows")
    print(f"  - traffic_volume:       {len(traffic_df):,} rows")
    print(f"  - accidents:            {len(accidents_df):,} rows")
    print(f"  - resource_deployments: {len(deployments_df):,} rows")


if __name__ == "__main__":
    main()
