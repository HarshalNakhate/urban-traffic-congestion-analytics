"""
Geospatial Hotspot Clustering (DBSCAN) & Interactive Dark-Mode Folium Map Generator.

Runs scikit-learn DBSCAN on NYC accident coordinates weighted by severity_weight,
identifying exact intersection hotspots. Exports:
  - exports/hotspot_clusters.geojson
  - reports/hotspot_map.html
  - data/processed/hotspot_clusters.json
  - dashboard/src/data/hotspot_clusters.json
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
import folium
from folium.plugins import HeatMap
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "traffic_analytics.db"
GEO_RAW_PATH = ROOT_DIR / "data" / "raw" / "accidents_geo.csv"
EXPORTS_DIR = ROOT_DIR / "exports"
REPORTS_DIR = ROOT_DIR / "reports"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DASHBOARD_DATA_DIR = ROOT_DIR / "dashboard" / "src" / "data"

EARTH_RADIUS_KM = 6371.0088


def load_geo_accidents() -> pd.DataFrame:
    """Load accident events with intersection coordinates and corridor risk context."""
    with sqlite3.connect(DB_PATH) as conn:
        loc_df = pd.read_sql_query("SELECT * FROM locations", conn)
        acc_df = pd.read_sql_query("SELECT * FROM accidents", conn)

    if GEO_RAW_PATH.exists():
        geo_df = pd.read_csv(GEO_RAW_PATH)
        return geo_df

    # Deterministic fallback if only SQLite is present
    rng = np.random.default_rng(42)
    merged = acc_df.merge(loc_df, on="location_id", how="left")
    merged["latitude"] = merged["latitude"] + rng.normal(0, 0.001, size=len(merged))
    merged["longitude"] = merged["longitude"] + rng.normal(0, 0.0012, size=len(merged))
    merged["intersection"] = merged["corridor_name"] + " Corridor"
    return merged


def run_dbscan_clustering(geo_df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """
    Cluster accident coordinates using Haversine DBSCAN (~250m epsilon)
    with sample_weight=severity_weight.
    """
    coords_rad = np.radians(geo_df[["latitude", "longitude"]].to_numpy())
    eps_km = 0.25  # 250-meter intersection cluster radius
    eps_rad = eps_km / EARTH_RADIUS_KM

    db = DBSCAN(eps=eps_rad, min_samples=12, metric="haversine")
    labels = db.fit_predict(coords_rad, sample_weight=geo_df["severity_weight"].to_numpy())

    clustered = geo_df.copy()
    clustered["cluster_id"] = labels
    clustered["hour_of_day"] = pd.to_datetime(clustered["timestamp"]).dt.hour

    # Load corridor risk scores if already computed for consistent coloring
    dash_path = PROCESSED_DIR / "dashboard_data.json"
    corridor_risk_map = {}
    if dash_path.exists():
        dash_data = json.loads(dash_path.read_text(encoding="utf-8"))
        corridor_risk_map = {c["corridor_name"]: c["risk_score"] for c in dash_data.get("corridors", [])}

    clusters_summary = []
    valid_clusters = clustered[clustered["cluster_id"] >= 0]
    max_cluster_weight = (
        valid_clusters.groupby("cluster_id")["severity_weight"].sum().max()
        if not valid_clusters.empty
        else 1.0
    )

    for cid, grp in valid_clusters.groupby("cluster_id"):
        weights = grp["severity_weight"].to_numpy()
        center_lat = float(np.average(grp["latitude"], weights=weights))
        center_lon = float(np.average(grp["longitude"], weights=weights))
        total_weight = int(grp["severity_weight"].sum())
        incident_count = int(len(grp))
        casualties = int(grp["casualties"].sum())
        corridor_name = str(grp["corridor_name"].mode().iloc[0])
        borough = str(grp["borough"].mode().iloc[0])
        intersection = str(grp["intersection"].mode().iloc[0])
        top_factor = str(grp["contributing_factor"].mode().iloc[0])
        peak_hour = int(grp["hour_of_day"].mode().iloc[0])

        # Blend local severity density with corridor composite risk score
        local_norm = (total_weight / max(1.0, float(max_cluster_weight))) * 100.0
        base_corridor_risk = float(corridor_risk_map.get(corridor_name, 70.0))
        cluster_risk = round(float(np.clip(0.50 * local_norm + 0.50 * base_corridor_risk, 35.0, 98.0)), 1)

        sev_counts = grp["severity"].value_counts().to_dict()
        clusters_summary.append(
            {
                "cluster_id": int(cid),
                "corridor_name": corridor_name,
                "borough": borough,
                "intersection": intersection,
                "latitude": round(center_lat, 6),
                "longitude": round(center_lon, 6),
                "incident_count": incident_count,
                "total_severity_weight": total_weight,
                "casualties": casualties,
                "risk_score": cluster_risk,
                "top_contributing_factor": top_factor,
                "peak_hour": peak_hour,
                "severe_or_fatal": int(sev_counts.get("Severe", 0) + sev_counts.get("Fatal", 0)),
            }
        )

    clusters_summary.sort(key=lambda x: x["risk_score"], reverse=True)
    return clustered, clusters_summary


def export_geojson(clusters_summary: list[dict]) -> Path:
    """Write DBSCAN hotspot clusters to GeoJSON FeatureCollection."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    features = []
    for c in clusters_summary:
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [c["longitude"], c["latitude"]],
                },
                "properties": {k: v for k, v in c.items() if k not in ("latitude", "longitude")},
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    out_path = EXPORTS_DIR / "hotspot_clusters.geojson"
    out_path.write_text(json.dumps(geojson, indent=2), encoding="utf-8")
    return out_path


def build_folium_map(clustered_df: pd.DataFrame, clusters_summary: list[dict]) -> Path:
    """Generate standalone interactive dark-mode Folium hotspot map."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    nyc_map = folium.Map(
        location=[40.7306, -73.9352],
        zoom_start=11,
        tiles=None,
        control_scale=True,
    )
    folium.TileLayer(
        tiles="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="&copy; OpenStreetMap contributors",
        name="OpenStreetMap Dark",
        control=False,
    ).add_to(nyc_map)

    nyc_map.get_root().header.add_child(
        folium.Element(
            """
            <style>
              html, body { background: #0B0E14; }
              .leaflet-container { background: #0B0E14 !important; }
              .leaflet-tile-pane {
                filter: invert(100%) hue-rotate(180deg) brightness(95%) contrast(90%);
              }
            </style>
            """
        )
    )

    # Weighted density heat layer
    heat_data = [
        [float(r["latitude"]), float(r["longitude"]), float(r["severity_weight"])]
        for _, r in clustered_df.iterrows()
    ]
    HeatMap(
        heat_data,
        name="Crash Severity Heatmap",
        radius=16,
        blur=14,
        min_opacity=0.35,
        gradient={"0.2": "#4D7C5B", "0.5": "#EAB308", "0.8": "#F97316", "1.0": "#EF4444"},
    ).add_to(nyc_map)

    # Cluster circle markers
    cluster_layer = folium.FeatureGroup(name="DBSCAN Intersection Hotspots")
    for c in clusters_summary:
        score = c["risk_score"]
        color = "#EF4444" if score >= 80 else ("#F97316" if score >= 65 else "#EAB308")
        radius = max(7, min(22, 5 + c["incident_count"] * 0.22))

        popup_html = f"""
        <div style="font-family: Inter, Arial, sans-serif; min-width: 220px; color: #111827;">
          <h4 style="margin:0 0 6px 0; font-size:14px;">{c['intersection']}</h4>
          <div style="font-size:12px; line-height:1.5;">
            <b>Corridor:</b> {c['corridor_name']} ({c['borough']})<br/>
            <b>Risk Score:</b> <span style="color:{color}; font-weight:700;">{c['risk_score']}/100</span><br/>
            <b>Incidents:</b> {c['incident_count']} (Severe/Fatal: {c['severe_or_fatal']})<br/>
            <b>Casualties:</b> {c['casualties']}<br/>
            <b>Peak Crash Hour:</b> {c['peak_hour']:02d}:00<br/>
            <b>Top Factor:</b> {c['top_contributing_factor']}
          </div>
        </div>
        """
        folium.CircleMarker(
            location=[c["latitude"], c["longitude"]],
            radius=radius,
            color=color,
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.65,
            tooltip=f"{c['intersection']} | Risk {c['risk_score']} | {c['incident_count']} incidents",
            popup=folium.Popup(popup_html, max_width=280),
        ).add_to(cluster_layer)

    cluster_layer.add_to(nyc_map)
    if clusters_summary:
        lats = [c["latitude"] for c in clusters_summary]
        lons = [c["longitude"] for c in clusters_summary]
        nyc_map.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30))
    folium.LayerControl(collapsed=False).add_to(nyc_map)

    out_path = REPORTS_DIR / "hotspot_map.html"
    nyc_map.save(str(out_path))
    return out_path


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA_DIR.mkdir(parents=True, exist_ok=True)

    geo_df = load_geo_accidents()
    clustered_df, clusters_summary = run_dbscan_clustering(geo_df)
    geojson_path = export_geojson(clusters_summary)
    map_path = build_folium_map(clustered_df, clusters_summary)

    payload = json.dumps({"clusters": clusters_summary}, indent=2)
    (PROCESSED_DIR / "hotspot_clusters.json").write_text(payload, encoding="utf-8")
    (DASHBOARD_DATA_DIR / "hotspot_clusters.json").write_text(payload, encoding="utf-8")

    print(f"[geospatial_hotspots] Discovered {len(clusters_summary)} DBSCAN intersection hotspots")
    print(f"  - GeoJSON: {geojson_path}")
    print(f"  - Map:     {map_path}")


if __name__ == "__main__":
    main()
