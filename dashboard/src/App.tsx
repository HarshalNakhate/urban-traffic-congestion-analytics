import { useMemo, useState } from 'react'
import { Activity, AlertOctagon, Car, Map as MapIcon, ShieldCheck } from 'lucide-react'
import rawDashboardData from './data/dashboard_data.json'
import rawHotspotData from './data/hotspot_clusters.json'
import type { CorridorRisk, DashboardData, HotspotData } from './types'
import { TimelineScrubber } from './components/TimelineScrubber'
import { BoroughBarChart } from './components/BoroughBarChart'
import { WeeklyHeatmap } from './components/WeeklyHeatmap'
import { RiskCorridorsTable } from './components/RiskCorridorsTable'
import { DeploymentHistoryChart } from './components/DeploymentHistoryChart'
import { InterventionModal } from './components/InterventionModal'
import { HotspotMapSimulator } from './components/HotspotMapSimulator'

const dashboardData = rawDashboardData as DashboardData
const hotspotData = rawHotspotData as HotspotData

const BOROUGHS = ['All', 'Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island']

export function App() {
  const [selectedBorough, setSelectedBorough] = useState<string>('All')
  const [selectedHour, setSelectedHour] = useState<number | null>(null)
  const [showToday, setShowToday] = useState<boolean>(true)
  const [showYesterday, setShowYesterday] = useState<boolean>(true)
  const [activeTab, setActiveTab] = useState<'overview' | 'geospatial'>('overview')
  const [activeCorridor, setActiveCorridor] = useState<CorridorRisk | null>(null)

  const filteredCorridors = useMemo(() => {
    if (selectedBorough === 'All') return dashboardData.corridors
    return dashboardData.corridors.filter((c) => c.borough === selectedBorough)
  }, [selectedBorough])

  const activeHeatmap = useMemo(() => {
    return dashboardData.weekly_heatmap[selectedBorough] ?? dashboardData.weekly_heatmap.All
  }, [selectedBorough])

  const activeDeployments = useMemo(() => {
    return dashboardData.resource_history[selectedBorough] ?? dashboardData.resource_history.All
  }, [selectedBorough])

  const dynamicAvgCongestion = useMemo(() => {
    if (selectedHour === null && selectedBorough === 'All') {
      return dashboardData.metadata.avg_citywide_congestion
    }
    const targetBoroughs =
      selectedBorough === 'All'
        ? dashboardData.borough_congestion
        : dashboardData.borough_congestion.filter((b) => b.borough === selectedBorough)

    if (targetBoroughs.length === 0) return dashboardData.metadata.avg_citywide_congestion

    const vals = targetBoroughs.map((b) =>
      selectedHour !== null
        ? (b.hourly_avg[String(selectedHour)] ?? b.avg_congestion)
        : b.avg_congestion
    )
    return +(vals.reduce((acc, v) => acc + v, 0) / vals.length).toFixed(1)
  }, [selectedBorough, selectedHour])

  return (
    <div className="min-h-screen bg-[#0B0E14] text-[#F3F4F6]">
      <div className="mx-auto max-w-[1440px] space-y-4 px-4 py-5 sm:px-6">
        {/* Top Command Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 rounded-lg border border-[#1F2633] bg-[#131722] px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-sky-500/30 bg-sky-500/10">
              <Activity className="h-5 w-5 text-[#38BDF8]" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-[#F3F4F6] sm:text-xl">
                Urban Traffic Congestion &amp; Accident Hotspot Analytics
              </h1>
              <p className="text-xs text-[#9CA3AF]">
                NYC Mobility Ops Center · Window {dashboardData.metadata.date_range_start} to{' '}
                {dashboardData.metadata.date_range_end} ·{' '}
                {dashboardData.metadata.total_traffic_records.toLocaleString()} telemetry records
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {/* Borough Filter */}
            <select
              value={selectedBorough}
              onChange={(e) => setSelectedBorough(e.target.value)}
              aria-label="Filter by Borough"
              className="rounded-md border border-[#1F2633] bg-[#0B0E14] px-3 py-1.5 text-xs font-medium text-[#F3F4F6] focus:border-sky-500 focus:outline-none"
            >
              {BOROUGHS.map((b) => (
                <option key={b} value={b}>
                  {b === 'All' ? 'All Boroughs (NYC)' : b}
                </option>
              ))}
            </select>

            {/* View Switcher */}
            <div className="flex rounded-md border border-[#1F2633] bg-[#0B0E14] p-0.5 text-xs">
              <button
                type="button"
                onClick={() => setActiveTab('overview')}
                className={`rounded px-3 py-1 font-medium transition ${
                  activeTab === 'overview'
                    ? 'bg-[#1F2633] text-[#F3F4F6]'
                    : 'text-[#9CA3AF] hover:text-[#F3F4F6]'
                }`}
              >
                Command Center
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('geospatial')}
                className={`flex items-center gap-1.5 rounded px-3 py-1 font-medium transition ${
                  activeTab === 'geospatial'
                    ? 'bg-[#1F2633] text-[#F3F4F6]'
                    : 'text-[#9CA3AF] hover:text-[#F3F4F6]'
                }`}
              >
                <MapIcon className="h-3.5 w-3.5" />
                Hotspot Map &amp; Simulator
              </button>
            </div>
          </div>
        </header>

        {/* Compact KPI Strip */}
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-lg border border-[#1F2633] bg-[#131722] px-4 py-3">
            <div className="flex items-center justify-between text-xs text-[#9CA3AF]">
              <span>Congestion Index</span>
              <Car className="h-3.5 w-3.5 text-amber-400" />
            </div>
            <div className="mt-1 text-xl font-bold text-[#F3F4F6]">
              {dynamicAvgCongestion}
              <span className="ml-1 text-xs font-normal text-[#9CA3AF]">/ 100</span>
            </div>
          </div>

          <div className="rounded-lg border border-[#1F2633] bg-[#131722] px-4 py-3">
            <div className="flex items-center justify-between text-xs text-[#9CA3AF]">
              <span>12M Incidents</span>
              <AlertOctagon className="h-3.5 w-3.5 text-red-400" />
            </div>
            <div className="mt-1 text-xl font-bold text-[#F3F4F6]">
              {filteredCorridors
                .reduce((acc, c) => acc + c.incidents_total, 0)
                .toLocaleString()}
            </div>
          </div>

          <div className="rounded-lg border border-[#1F2633] bg-[#131722] px-4 py-3">
            <div className="flex items-center justify-between text-xs text-[#9CA3AF]">
              <span>Highest Risk Corridor</span>
              <ShieldCheck className="h-3.5 w-3.5 text-orange-400" />
            </div>
            <div className="mt-1 truncate text-base font-bold text-red-400">
              {filteredCorridors[0]?.corridor_name ?? 'N/A'}{' '}
              <span className="text-xs text-[#9CA3AF]">
                ({filteredCorridors[0]?.risk_score ?? 0})
              </span>
            </div>
          </div>

          <div className="rounded-lg border border-[#1F2633] bg-[#131722] px-4 py-3">
            <div className="flex items-center justify-between text-xs text-[#9CA3AF]">
              <span>Peak Anomalies (Z&gt;2)</span>
              <Activity className="h-3.5 w-3.5 text-sky-400" />
            </div>
            <div className="mt-1 text-xl font-bold text-[#38BDF8]">
              {dashboardData.metadata.anomalies_count}
              <span className="ml-1.5 text-xs font-normal text-[#9CA3AF]">
                Severe/Fatal {dashboardData.metadata.severe_fatal_rate_pct}%
              </span>
            </div>
          </div>
        </div>

        {/* Interactive 24-Hour Timeline Bar */}
        <TimelineScrubber
          timeline={dashboardData.timeline_24h}
          selectedBorough={selectedBorough}
          selectedHour={selectedHour}
          onSelectHour={setSelectedHour}
          showToday={showToday}
          showYesterday={showYesterday}
          onToggleToday={() => setShowToday((v) => !v)}
          onToggleYesterday={() => setShowYesterday((v) => !v)}
          todayDate={dashboardData.metadata.today_date}
          yesterdayDate={dashboardData.metadata.yesterday_date}
        />

        {activeTab === 'overview' ? (
          <>
            {/* Row 1: Congestion by Borough + Weekly Congestion Heatmap */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <BoroughBarChart
                data={dashboardData.borough_congestion}
                selectedBorough={selectedBorough}
                selectedHour={selectedHour}
                onSelectBorough={setSelectedBorough}
              />
              <WeeklyHeatmap
                matrix={activeHeatmap}
                selectedBorough={selectedBorough}
                selectedHour={selectedHour}
                onSelectHour={setSelectedHour}
              />
            </div>

            {/* Row 2: Highest Risk Corridors + Resource Deployment History */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <RiskCorridorsTable
                corridors={filteredCorridors}
                onSelectCorridor={setActiveCorridor}
              />
              <DeploymentHistoryChart
                data={activeDeployments}
                selectedBorough={selectedBorough}
              />
            </div>

            {/* Row 3: Embedded Geospatial Hotspot Map & Intervention Simulator */}
            <HotspotMapSimulator
              clusters={hotspotData.clusters}
              corridors={filteredCorridors}
              selectedBorough={selectedBorough}
            />
          </>
        ) : (
          <HotspotMapSimulator
            clusters={hotspotData.clusters}
            corridors={filteredCorridors}
            selectedBorough={selectedBorough}
          />
        )}
      </div>

      {/* Targeted Intervention Modal */}
      <InterventionModal
        corridor={activeCorridor}
        onClose={() => setActiveCorridor(null)}
      />
    </div>
  )
}

export default App
