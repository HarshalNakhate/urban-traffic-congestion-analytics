import React, { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { MapPin, Sliders, TrendingDown } from 'lucide-react'
import type { CorridorRisk, HotspotCluster } from '../types'

interface HotspotMapSimulatorProps {
  clusters: HotspotCluster[]
  corridors: CorridorRisk[]
  selectedBorough: string
}

export const HotspotMapSimulator: React.FC<HotspotMapSimulatorProps> = ({
  clusters,
  corridors,
  selectedBorough,
}) => {
  const mapContainerRef = useRef<HTMLDivElement | null>(null)
  const mapInstanceRef = useRef<L.Map | null>(null)
  const layerGroupRef = useRef<L.LayerGroup | null>(null)

  const [targetCorridorId, setTargetCorridorId] = useState<number>(
    corridors[0]?.location_id ?? 1
  )
  const [officersAdded, setOfficersAdded] = useState<number>(2)
  const [signalsAdded, setSignalsAdded] = useState<number>(1)
  const [vmsAdded, setVmsAdded] = useState<number>(1)

  const filteredClusters =
    selectedBorough === 'All'
      ? clusters
      : clusters.filter((c) => c.borough === selectedBorough)

  const activeCorridor =
    corridors.find((c) => c.location_id === targetCorridorId) ?? corridors[0]

  // Intervention impact model:
  // Officers reduce risky driving/speeding, Signal Units relieve peak congestion, VMS reduces secondary crashes
  const riskReductionPts = Math.min(
    32,
    officersAdded * 3.8 + signalsAdded * 4.5 + vmsAdded * 2.2
  )
  const congestionDropPct = Math.min(
    28,
    officersAdded * 2.1 + signalsAdded * 5.2 + vmsAdded * 1.8
  )
  const projectedRisk = activeCorridor
    ? Math.max(20, +(activeCorridor.risk_score - riskReductionPts).toFixed(1))
    : 0
  const incidentsPrevented = activeCorridor
    ? Math.max(0, Math.round(activeCorridor.incidents_30d * (riskReductionPts / 100)))
    : 0

  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return

    const map = L.map(mapContainerRef.current, {
      center: [40.7306, -73.9352],
      zoom: 11,
      zoomControl: true,
    })

    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; OpenStreetMap &copy; CARTO',
      subdomains: 'abcd',
      maxZoom: 19,
    }).addTo(map)

    const group = L.layerGroup().addTo(map)
    mapInstanceRef.current = map
    layerGroupRef.current = group

    return () => {
      map.remove()
      mapInstanceRef.current = null
      layerGroupRef.current = null
    }
  }, [])

  useEffect(() => {
    const group = layerGroupRef.current
    const map = mapInstanceRef.current
    if (!group || !map) return

    group.clearLayers()

    filteredClusters.forEach((c) => {
      const color =
        c.risk_score >= 80 ? '#EF4444' : c.risk_score >= 65 ? '#F97316' : '#EAB308'
      const radius = Math.max(7, Math.min(20, 5 + c.incident_count * 0.22))

      const marker = L.circleMarker([c.latitude, c.longitude], {
        radius,
        color,
        weight: 2,
        fillColor: color,
        fillOpacity: 0.65,
      })

      marker.bindPopup(`
        <div style="min-width:190px;font-size:12px;line-height:1.5;">
          <div style="font-weight:700;font-size:13px;margin-bottom:4px;">${c.intersection}</div>
          <div><b>Corridor:</b> ${c.corridor_name} (${c.borough})</div>
          <div><b>Cluster Risk:</b> <span style="color:${color};font-weight:700;">${c.risk_score}/100</span></div>
          <div><b>Incidents:</b> ${c.incident_count} (Severe/Fatal: ${c.severe_or_fatal})</div>
          <div><b>Peak Hour:</b> ${String(c.peak_hour).padStart(2, '0')}:00 · ${c.top_contributing_factor}</div>
        </div>
      `)

      marker.addTo(group)
    })

    if (filteredClusters.length > 0) {
      const bounds = L.latLngBounds(
        filteredClusters.map((c) => [c.latitude, c.longitude] as [number, number])
      )
      map.fitBounds(bounds.pad(0.18), { maxZoom: 13 })
    }
  }, [filteredClusters])

  return (
    <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {/* Left 2/3: Interactive Leaflet Dark Geospatial Hotspot Map */}
      <div className="flex flex-col rounded-lg border border-[#1F2633] bg-[#131722] p-5 lg:col-span-2">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 text-red-400" />
            <div>
              <h3 className="text-base font-semibold text-[#F3F4F6]">
                DBSCAN Geospatial Accident Hotspot Clusters
              </h3>
              <p className="text-xs text-[#9CA3AF]">
                {filteredClusters.length} intersection clusters sized by crash count & colored by Risk Score
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-[#9CA3AF]">
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#EF4444]" /> Critical (≥80)
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#F97316]" /> High (65–79)
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#EAB308]" /> Moderate (&lt;65)
            </span>
          </div>
        </div>

        <div
          ref={mapContainerRef}
          className="h-[360px] w-full overflow-hidden rounded-lg border border-[#1F2633]"
        />
      </div>

      {/* Right 1/3: Interactive Intervention Simulator */}
      <div className="flex flex-col justify-between rounded-lg border border-[#1F2633] bg-[#131722] p-5">
        <div>
          <div className="mb-4 flex items-center gap-2">
            <Sliders className="h-4 w-4 text-sky-400" />
            <div>
              <h3 className="text-base font-semibold text-[#F3F4F6]">Intervention Simulator</h3>
              <p className="text-xs text-[#9CA3AF]">
                Model projected risk & congestion reduction
              </p>
            </div>
          </div>

          <label className="mb-1.5 block text-xs font-medium text-[#9CA3AF]">
            Target Corridor
          </label>
          <select
            value={targetCorridorId}
            onChange={(e) => setTargetCorridorId(Number(e.target.value))}
            className="mb-4 w-full rounded-md border border-[#1F2633] bg-[#0B0E14] px-3 py-2 text-sm text-[#F3F4F6] focus:border-sky-500 focus:outline-none"
          >
            {corridors.map((c) => (
              <option key={c.location_id} value={c.location_id}>
                {c.corridor_name} ({c.borough}) — Risk {c.risk_score}
              </option>
            ))}
          </select>

          <div className="space-y-4">
            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-[#9CA3AF]">Traffic Enforcement Officers</span>
                <span className="font-semibold text-[#38BDF8]">+{officersAdded} units</span>
              </div>
              <input
                type="range"
                min={0}
                max={6}
                value={officersAdded}
                onChange={(e) => setOfficersAdded(Number(e.target.value))}
                className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-[#1F2633] accent-[#38BDF8]"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-[#9CA3AF]">Dynamic Signal Timing Units</span>
                <span className="font-semibold text-[#C084FC]">+{signalsAdded} units</span>
              </div>
              <input
                type="range"
                min={0}
                max={4}
                value={signalsAdded}
                onChange={(e) => setSignalsAdded(Number(e.target.value))}
                className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-[#1F2633] accent-[#C084FC]"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-[#9CA3AF]">Variable Message Signs (VMS)</span>
                <span className="font-semibold text-[#4ADE80]">+{vmsAdded} boards</span>
              </div>
              <input
                type="range"
                min={0}
                max={4}
                value={vmsAdded}
                onChange={(e) => setVmsAdded(Number(e.target.value))}
                className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-[#1F2633] accent-[#4ADE80]"
              />
            </div>
          </div>
        </div>

        {/* Simulated Output Metrics */}
        {activeCorridor && (
          <div className="mt-5 rounded-lg border border-emerald-500/30 bg-emerald-500/5 p-4">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-400">
              <TrendingDown className="h-3.5 w-3.5" />
              Projected 30-Day Impact
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded bg-[#0B0E14] p-2 border border-[#1F2633]">
                <div className="text-[10px] text-[#9CA3AF]">New Risk</div>
                <div className="text-base font-bold text-emerald-400">{projectedRisk}</div>
                <div className="text-[10px] text-[#9CA3AF]">
                  from {activeCorridor.risk_score}
                </div>
              </div>
              <div className="rounded bg-[#0B0E14] p-2 border border-[#1F2633]">
                <div className="text-[10px] text-[#9CA3AF]">Congestion</div>
                <div className="text-base font-bold text-sky-400">
                  -{congestionDropPct.toFixed(1)}%
                </div>
                <div className="text-[10px] text-[#9CA3AF]">peak drop</div>
              </div>
              <div className="rounded bg-[#0B0E14] p-2 border border-[#1F2633]">
                <div className="text-[10px] text-[#9CA3AF]">Prevented</div>
                <div className="text-base font-bold text-amber-300">
                  ~{incidentsPrevented}
                </div>
                <div className="text-[10px] text-[#9CA3AF]">crashes/mo</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
