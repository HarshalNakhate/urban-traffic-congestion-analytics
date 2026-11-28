"""
One-Command End-to-End Analytics Pipeline Runner.

Executes all stages sequentially:
  1. scripts/generate_data.py        -> raw CSV datasets
  2. scripts/etl_to_sqlite.py        -> data/traffic_analytics.db & exports/bi_ready/*.csv
  3. scripts/timeseries_analysis.py  -> hourly_forecasts.json & dashboard_data.json
  4. scripts/geospatial_hotspots.py  -> hotspot_clusters.geojson & reports/hotspot_map.html
  5. scripts/generate_excel_report.py -> reports/Monthly_Traffic_Safety_Report.xlsx
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SCRIPTS = [
    "scripts/generate_data.py",
    "scripts/etl_to_sqlite.py",
    "scripts/timeseries_analysis.py",
    "scripts/geospatial_hotspots.py",
    "scripts/generate_excel_report.py",
]


def main() -> None:
    start_total = time.perf_counter()
    print("=" * 72)
    print("Urban Traffic Congestion & Accident Hotspot Analytics - Full Pipeline")
    print("=" * 72)

    for rel_script in SCRIPTS:
        script_path = ROOT_DIR / rel_script
        t0 = time.perf_counter()
        print(f"\n>>> Running {rel_script} ...")
        result = subprocess.run([sys.executable, str(script_path)], cwd=str(ROOT_DIR), check=False)
        if result.returncode != 0:
            raise SystemExit(f"Pipeline failed at {rel_script} with exit code {result.returncode}")
        print(f"    Completed in {time.perf_counter() - t0:.2f}s")

    print("\n" + "=" * 72)
    print(f"Pipeline completed successfully in {time.perf_counter() - start_total:.2f}s")
    print("=" * 72)


if __name__ == "__main__":
    main()
