import React from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Monitor, Radio, Shield, X } from 'lucide-react'
import type { CorridorRisk } from '../types'

interface InterventionModalProps {
  corridor: CorridorRisk | null
  onClose: () => void
}

export const InterventionModal: React.FC<InterventionModalProps> = ({ corridor, onClose }) => {
  if (!corridor) return null

  const peakHours = corridor.hourly_risk
    .filter((h) => h.risk_score >= 70)
    .map((h) => `${String(h.hour).padStart(2, '0')}:00`)

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-[#1F2633] bg-[#131722] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-start justify-between gap-4 border-b border-[#1F2633] pb-4">
          <div>
            <div className="flex items-center gap-2.5">
              <h3 className="text-lg font-bold text-[#F3F4F6]">{corridor.corridor_name}</h3>
              <span
                className={`rounded-md px-2 py-0.5 text-xs font-bold ${
                  corridor.risk_score >= 80
                    ? 'bg-red-500/20 text-red-400 border border-red-500/40'
                    : corridor.risk_score >= 65
                      ? 'bg-orange-500/20 text-orange-400 border border-orange-500/40'
                      : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                }`}
              >
                Risk {corridor.risk_score}/100 ({corridor.risk_tier})
              </span>
            </div>
            <p className="mt-1 text-xs text-[#9CA3AF]">
              {corridor.borough} · {corridor.road_type} · {corridor.lanes} lanes · Speed Limit{' '}
              {corridor.speed_limit_mph} mph
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-[#1F2633] bg-[#0B0E14] p-1.5 text-[#9CA3AF] hover:text-[#F3F4F6]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Composite Score Formula Breakdown */}
        <div className="mb-5 grid grid-cols-3 gap-3">
          <div className="rounded-lg border border-[#1F2633] bg-[#0B0E14] p-3">
            <div className="text-[11px] text-[#9CA3AF]">Accident Severity (40%)</div>
            <div className="mt-1 text-lg font-bold text-red-400">{corridor.s_accident}</div>
            <div className="text-[11px] text-[#9CA3AF]">
              {corridor.incidents_total} crashes (12M) · {corridor.casualties_total} casualties
            </div>
          </div>
          <div className="rounded-lg border border-[#1F2633] bg-[#0B0E14] p-3">
            <div className="text-[11px] text-[#9CA3AF]">Peak Congestion (35%)</div>
            <div className="mt-1 text-lg font-bold text-amber-400">{corridor.c_congestion}</div>
            <div className="text-[11px] text-[#9CA3AF]">
              24h Mean: {corridor.overall_congestion}
            </div>
          </div>
          <div className="rounded-lg border border-[#1F2633] bg-[#0B0E14] p-3">
            <div className="text-[11px] text-[#9CA3AF]">14d Trend Velocity (25%)</div>
            <div
              className={`mt-1 text-lg font-bold ${
                corridor.trend === 'UP' ? 'text-red-400' : 'text-emerald-400'
              }`}
            >
              {corridor.v_trend} ({corridor.trend === 'UP' ? '↑ Rising' : '↓ Falling'})
            </div>
            <div className="text-[11px] text-[#9CA3AF]">
              Top Factor: {corridor.top_contributing_factor}
            </div>
          </div>
        </div>

        {/* Hourly Risk Breakdown Chart */}
        <div className="mb-5 rounded-lg border border-[#1F2633] bg-[#0B0E14] p-4">
          <div className="mb-2 flex items-center justify-between">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-[#9CA3AF]">
              24-Hour Risk Profile
            </h4>
            <span className="text-xs text-[#9CA3AF]">
              High-Risk Hours: {peakHours.length > 0 ? peakHours.slice(0, 6).join(', ') : 'None ≥70'}
            </span>
          </div>
          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={corridor.hourly_risk} margin={{ top: 6, right: 6, left: -20, bottom: 0 }}>
                <CartesianGrid stroke="#1F2633" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="hour"
                  tick={{ fill: '#9CA3AF', fontSize: 10 }}
                  axisLine={{ stroke: '#1F2633' }}
                  tickLine={false}
                />
                <YAxis
                  domain={[0, 100]}
                  tick={{ fill: '#9CA3AF', fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#131722',
                    borderColor: '#1F2633',
                    borderRadius: 8,
                    color: '#F3F4F6',
                    fontSize: 12,
                  }}
                  labelFormatter={(h) => `Hour ${String(h).padStart(2, '0')}:00`}
                />
                <Bar dataKey="risk_score" name="Hourly Risk" radius={[3, 3, 0, 0]}>
                  {corridor.hourly_risk.map((pt) => (
                    <Cell
                      key={pt.hour}
                      fill={
                        pt.risk_score >= 80
                          ? '#EF4444'
                          : pt.risk_score >= 65
                            ? '#F97316'
                            : '#4D7C5B'
                      }
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recommended Resource Allocation */}
        <div className="rounded-lg border border-sky-500/30 bg-sky-500/5 p-4">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold text-sky-300">
            <AlertTriangle className="h-4 w-4" />
            Targeted Intervention Directive
          </div>
          <p className="mb-3 text-xs leading-relaxed text-[#F3F4F6]">
            {corridor.recommended_intervention}
          </p>
          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="rounded border border-[#1F2633] bg-[#0B0E14] p-2.5">
              <Shield className="mx-auto mb-1 h-4 w-4 text-[#38BDF8]" />
              <div className="text-base font-bold text-[#F3F4F6]">
                {corridor.recommended_resources.officers}
              </div>
              <div className="text-[11px] text-[#9CA3AF]">Traffic Officers</div>
            </div>
            <div className="rounded border border-[#1F2633] bg-[#0B0E14] p-2.5">
              <Radio className="mx-auto mb-1 h-4 w-4 text-[#C084FC]" />
              <div className="text-base font-bold text-[#F3F4F6]">
                {corridor.recommended_resources.signal_units}
              </div>
              <div className="text-[11px] text-[#9CA3AF]">Signal Timing Units</div>
            </div>
            <div className="rounded border border-[#1F2633] bg-[#0B0E14] p-2.5">
              <Monitor className="mx-auto mb-1 h-4 w-4 text-[#4ADE80]" />
              <div className="text-base font-bold text-[#F3F4F6]">
                {corridor.recommended_resources.vms_boards}
              </div>
              <div className="text-[11px] text-[#9CA3AF]">VMS Boards</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
