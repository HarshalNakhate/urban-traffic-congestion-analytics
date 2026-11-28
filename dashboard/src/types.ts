export type Borough =
  | 'Manhattan'
  | 'Brooklyn'
  | 'Queens'
  | 'Bronx'
  | 'Staten Island'

export interface TimelinePoint {
  hour: number
  label: string
  today: number
  yesterday: number
  today_by_borough: Record<string, number>
  yesterday_by_borough: Record<string, number>
}

export interface BoroughCongestion {
  borough: Borough
  color: string
  avg_congestion: number
  peak_congestion: number
  offpeak_congestion: number
  peak_delta: number
  avg_speed_mph: number
  hourly_avg: Record<string, number>
}

export interface HeatmapRow {
  day: string
  hours: number[]
}

export interface HourlyRiskPoint {
  hour: number
  congestion: number
  incidents: number
  risk_score: number
}

export interface CorridorRisk {
  location_id: number
  corridor_name: string
  borough: Borough
  road_type: string
  speed_limit_mph: number
  lanes: number
  latitude: number
  longitude: number
  risk_score: number
  risk_tier: 'Critical' | 'High' | 'Moderate'
  s_accident: number
  c_congestion: number
  overall_congestion: number
  v_trend: number
  trend: 'UP' | 'DOWN'
  incidents_total: number
  incidents_30d: number
  casualties_total: number
  severity_breakdown: {
    Minor: number
    Moderate: number
    Severe: number
    Fatal: number
  }
  top_contributing_factor: string
  recommended_intervention: string
  recommended_resources: {
    officers: number
    signal_units: number
    vms_boards: number
  }
  hourly_risk: HourlyRiskPoint[]
}

export interface ResourceHistoryPoint {
  date: string
  label: string
  officers: number
  signal_units: number
  vms_boards: number
  daily_incidents?: number
  avg_risk_delta?: number
}

export interface AnomalyEvent {
  timestamp: string
  location_id: number
  corridor_name: string
  borough: Borough
  hour_of_day: number
  congestion_score: number
  ma_7d: number
  z_score: number
}

export interface DashboardData {
  metadata: {
    today_date: string
    yesterday_date: string
    date_range_start: string
    date_range_end: string
    total_traffic_records: number
    total_incidents: number
    severe_fatal_rate_pct: number
    avg_citywide_congestion: number
    top_risk_corridor: string
    anomalies_count: number
  }
  timeline_24h: TimelinePoint[]
  borough_congestion: BoroughCongestion[]
  weekly_heatmap: Record<string, HeatmapRow[]>
  corridors: CorridorRisk[]
  resource_history: Record<string, ResourceHistoryPoint[]>
  anomalies: AnomalyEvent[]
}

export interface HotspotCluster {
  cluster_id: number
  corridor_name: string
  borough: Borough
  intersection: string
  latitude: number
  longitude: number
  incident_count: number
  total_severity_weight: number
  casualties: number
  risk_score: number
  top_contributing_factor: string
  peak_hour: number
  severe_or_fatal: number
}

export interface HotspotData {
  clusters: HotspotCluster[]
}
