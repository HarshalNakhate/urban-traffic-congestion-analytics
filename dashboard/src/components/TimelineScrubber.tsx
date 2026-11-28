import React from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Clock, RotateCcw } from 'lucide-react'
import type { TimelinePoint } from '../types'

interface TimelineScrubberProps {
  timeline: TimelinePoint[]
  selectedBorough: string
  selectedHour: number | null
  onSelectHour: (hour: number | null) => void
  showToday: boolean
  showYesterday: boolean
  onToggleToday: () => void
  onToggleYesterday: () => void
  todayDate: string
  yesterdayDate: string
}

const TICK_HOURS = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22]

function formatTickLabel(h: number): string {
  if (h === 0) return '12AM'
  if (h === 12) return '12PM'
  return h < 12 ? `${h}AM` : `${h - 12}PM`
}

export const TimelineScrubber: React.FC<TimelineScrubberProps> = ({
  timeline,
  selectedBorough,
  selectedHour,
  onSelectHour,
  showToday,
  showYesterday,
  onToggleToday,
  onToggleYesterday,
  todayDate,
  yesterdayDate,
}) => {
  const chartData = timeline.map((pt) => {
    const todayVal =
      selectedBorough === 'All'
        ? pt.today
        : (pt.today_by_borough[selectedBorough] ?? pt.today)
    const yestVal =
      selectedBorough === 'All'
        ? pt.yesterday
        : (pt.yesterday_by_borough[selectedBorough] ?? pt.yesterday)
    return {
      hour: pt.hour,
      label: pt.label,
      today: todayVal,
      yesterday: yestVal,
    }
  })

  const activePoint =
    selectedHour !== null ? chartData.find((d) => d.hour === selectedHour) : null

  return (
    <section className="rounded-lg border border-[#1F2633] bg-[#131722] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Clock className="h-4 w-4 text-sky-400" />
          <h2 className="text-sm font-semibold tracking-wide text-[#F3F4F6]">
            24-Hour Congestion Timeline Scrubber
          </h2>
          {selectedHour !== null && activePoint ? (
            <span className="rounded-full border border-sky-500/40 bg-sky-500/10 px-2.5 py-0.5 text-xs font-medium text-sky-300">
              Selected: {formatTickLabel(selectedHour)} · Today {activePoint.today} / Yesterday{' '}
              {activePoint.yesterday}
            </span>
          ) : (
            <span className="text-xs text-[#9CA3AF]">
              Drag slider or click any hour to slice borough metrics
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onToggleToday}
            className={`flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium transition ${
              showToday
                ? 'border-sky-400/50 bg-sky-500/15 text-sky-300'
                : 'border-[#1F2633] bg-[#0B0E14] text-[#9CA3AF]'
            }`}
          >
            <span className="h-2 w-2 rounded-full bg-[#38BDF8]" />
            Today ({todayDate})
          </button>

          <button
            type="button"
            onClick={onToggleYesterday}
            className={`flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium transition ${
              showYesterday
                ? 'border-slate-400/50 bg-slate-500/15 text-slate-200'
                : 'border-[#1F2633] bg-[#0B0E14] text-[#9CA3AF]'
            }`}
          >
            <span className="h-2 w-2 rounded-full bg-[#9CA3AF]" />
            Yesterday ({yesterdayDate})
          </button>

          {selectedHour !== null && (
            <button
              type="button"
              onClick={() => onSelectHour(null)}
              className="flex items-center gap-1 rounded-md border border-[#1F2633] bg-[#0B0E14] px-2.5 py-1 text-xs text-[#9CA3AF] hover:border-slate-500 hover:text-[#F3F4F6]"
            >
              <RotateCcw className="h-3 w-3" />
              All 24h
            </button>
          )}
        </div>
      </div>

      <div className="h-36 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={chartData}
            margin={{ top: 6, right: 14, left: -18, bottom: 0 }}
            onClick={(state) => {
              if (state && typeof state.activeLabel === 'number') {
                onSelectHour(state.activeLabel)
              } else if (state && state.activeTooltipIndex !== undefined) {
                onSelectHour(state.activeTooltipIndex)
              }
            }}
          >
            <CartesianGrid stroke="#1F2633" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="hour"
              ticks={TICK_HOURS}
              tickFormatter={formatTickLabel}
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              axisLine={{ stroke: '#1F2633' }}
              tickLine={false}
            />
            <YAxis
              domain={[0, 100]}
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0B0E14',
                borderColor: '#1F2633',
                borderRadius: 8,
                color: '#F3F4F6',
                fontSize: 12,
              }}
              labelFormatter={(h) => `Hour: ${formatTickLabel(Number(h))} (${String(h).padStart(2, '0')}:00)`}
            />
            {selectedHour !== null && (
              <ReferenceLine x={selectedHour} stroke="#38BDF8" strokeDasharray="4 4" />
            )}
            {showYesterday && (
              <Line
                type="monotone"
                dataKey="yesterday"
                name="Yesterday"
                stroke="#64748B"
                strokeWidth={2}
                strokeDasharray="4 4"
                dot={false}
                activeDot={{ r: 4, fill: '#94A3B8' }}
              />
            )}
            {showToday && (
              <Line
                type="monotone"
                dataKey="today"
                name="Today"
                stroke="#38BDF8"
                strokeWidth={2.5}
                dot={{ r: 2.5, fill: '#38BDF8', strokeWidth: 0 }}
                activeDot={{ r: 5, fill: '#38BDF8' }}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Interactive Hour Scrubber Slider */}
      <div className="mt-2 flex items-center gap-3 px-2">
        <span className="text-[11px] font-medium text-[#9CA3AF]">12AM</span>
        <input
          type="range"
          min={0}
          max={23}
          value={selectedHour ?? 8}
          onChange={(e) => onSelectHour(Number(e.target.value))}
          aria-label="Select hour of day"
          className="h-1.5 w-full cursor-pointer appearance-none rounded-lg bg-[#1F2633] accent-[#38BDF8]"
        />
        <span className="text-[11px] font-medium text-[#9CA3AF]">11PM</span>
      </div>
    </section>
  )
}
