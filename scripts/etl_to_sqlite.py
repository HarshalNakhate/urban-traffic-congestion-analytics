"""
ETL Script: Load synthetic CSVs into SQLite (data/traffic_analytics.db),
execute analytical SQL queries, and export Power BI / Tableau-ready star-schema CSVs.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
DB_PATH = ROOT_DIR / "data" / "traffic_analytics.db"
SCHEMA_PATH = ROOT_DIR / "sql" / "schema.sql"
SEED_PATH = ROOT_DIR / "sql" / "seed_data.sql"
BI_EXPORT_DIR = ROOT_DIR / "exports" / "bi_ready"


def create_database(conn: sqlite3.Connection) -> None:
    """Initialize SQLite schema and load all raw tables."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)

    # Seed locations via SQL, or load from CSV if modified
    if SEED_PATH.exists():
        conn.executescript(SEED_PATH.read_text(encoding="utf-8"))
    else:
        pd.read_csv(RAW_DIR / "locations.csv").to_sql("locations", conn, if_exists="append", index=False)

    for table_name, filename in [
        ("traffic_volume", "traffic_volume.csv"),
        ("accidents", "accidents.csv"),
        ("resource_deployments", "resource_deployments.csv"),
    ]:
        df = pd.read_csv(RAW_DIR / filename)
        df.to_sql(table_name, conn, if_exists="append", index=False)

    conn.commit()


def export_bi_star_schema(conn: sqlite3.Connection) -> None:
    """Export normalized star-schema CSVs to exports/bi_ready/ for Power BI & Tableau."""
    BI_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    dim_locations = pd.read_sql_query(
        """
        SELECT
            location_id,
            borough,
            corridor_name,
            latitude,
            longitude,
            road_type,
            speed_limit_mph,
            lanes
        FROM locations
        ORDER BY location_id
        """,
        conn,
    )
    dim_locations.to_csv(BI_EXPORT_DIR / "dim_locations.csv", index=False)

    fact_traffic = pd.read_sql_query(
        """
        SELECT
            record_id,
            location_id,
            timestamp,
            DATE(timestamp) AS date_key,
            hour_of_day,
            day_of_week,
            CASE WHEN hour_of_day IN (7, 8, 9, 16, 17, 18, 19) THEN 1 ELSE 0 END AS is_peak_hour,
            vehicle_count,
            avg_speed_mph,
            congestion_score
        FROM traffic_volume
        ORDER BY timestamp, location_id
        """,
        conn,
    )
    fact_traffic.to_csv(BI_EXPORT_DIR / "fact_traffic.csv", index=False)

    fact_accidents = pd.read_sql_query(
        """
        SELECT
            accident_id,
            location_id,
            timestamp,
            DATE(timestamp) AS date_key,
            CAST(strftime('%H', timestamp) AS INTEGER) AS hour_of_day,
            severity,
            severity_weight,
            casualties,
            weather_condition,
            contributing_factor
        FROM accidents
        ORDER BY timestamp, accident_id
        """,
        conn,
    )
    fact_accidents.to_csv(BI_EXPORT_DIR / "fact_accidents.csv", index=False)

    fact_deployments = pd.read_sql_query(
        """
        SELECT
            deployment_id,
            deployment_date,
            location_id,
            officers_assigned,
            signal_units_active,
            vms_boards_deployed,
            (officers_assigned + signal_units_active + vms_boards_deployed) AS total_units,
            post_intervention_risk_delta
        FROM resource_deployments
        ORDER BY deployment_date, location_id
        """,
        conn,
    )
    fact_deployments.to_csv(BI_EXPORT_DIR / "fact_deployments.csv", index=False)

    print(f"[etl_to_sqlite] Exported BI star-schema CSVs to {BI_EXPORT_DIR}")
    for fname in ("dim_locations.csv", "fact_traffic.csv", "fact_accidents.csv", "fact_deployments.csv"):
        path = BI_EXPORT_DIR / fname
        size_kb = path.stat().st_size / 1024.0
        print(f"  - {fname:<22} ({size_kb:,.1f} KB)")


def verify_analytical_queries(conn: sqlite3.Connection) -> None:
    """Run all 5 analytical queries from sql/analytical_queries.sql to verify syntax & results."""
    sql_text = (ROOT_DIR / "sql" / "analytical_queries.sql").read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip() and not s.strip().startswith("--") or "SELECT" in s]
    select_queries = []
    for chunk in sql_text.split(";"):
        lines = [ln for ln in chunk.splitlines() if not ln.strip().startswith("--") and ln.strip()]
        cleaned = "\n".join(lines).strip()
        if cleaned:
            select_queries.append(cleaned)

    print(f"[etl_to_sqlite] Verified {len(select_queries)} analytical SQL queries:")
    for idx, query in enumerate(select_queries, start=1):
        df = pd.read_sql_query(query, conn)
        print(f"  - Query {idx}: returned {len(df)} rows")
    _ = statements


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        create_database(conn)
        export_bi_star_schema(conn)
        verify_analytical_queries(conn)

    print(f"[etl_to_sqlite] SQLite database ready at {DB_PATH}")


if __name__ == "__main__":
    main()
