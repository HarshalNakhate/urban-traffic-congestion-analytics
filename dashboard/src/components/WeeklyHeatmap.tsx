import React, { useState } from 'react'
import type { HeatmapRow } from '../types'

interface WeeklyHeatmapProps {
  matrix: HeatmapRow[]
  selectedBorough: string
  selectedHour: number | null
  onSelectHour: (hour: number | null) => void
}

/**
 * Interpolates congestion score (10..95) from Muted Olive Green (#4D7C5B)
 * through Transition Amber (#EAB308) to Bright Crimson Red (#DC2626).
 */
function getHeatColor(score: number): string {
  const clamped = Math.max(10, Math.min(95, score))
  const t = (clamped - 10) / 85

  const lerp = (a: number, b: number, f: number) => Math.round(a + (b - a) * f)

  if (t <= 0.5) {
    const f = t * 2
    // #4D7C5B -> #EAB308
    const r = lerp(77, 234, f)
    const g = lerp(124, 179, f)
    const b = lerp(91, 8, f)
    return `rgb(${r}, ${g}, ${b})`
  } else {
    const f = (t - 0.5) * 2
    // #EAB308 -> #DC2626
    const r = lerp(234, 220, f)
    const g = lerp(179, 38, f)
    const b = lerp(8, 38, f)
    return `rgb(${r}, ${g}, ${b})`
  }
}

export const WeeklyHeatmap: React.FC<WeeklyHeatmapProps> = ({
  matrix,
  selectedBorough,
  selectedHour,
  onSelectHour,
}) => {
  const [hovered, setHovered] = useState<{ day: string; hour: number; val: number } | null>(null)

  return (
    <div className="flex flex-col justify-between rounded-lg border border-[#1F2633] bg-[#131722] p-5">
      <div>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-[#F3F4F6]">Weekly Congestion Heatmap</h3>
            <p className="text-xs text-[#9CA3AF]">
              7×24 matrix ({selectedBorough === 'All' ? 'Citywide' : selectedBorough}) · Click any cell to inspect hour
            </p>
          </div>
          {hovered ? (
            <div className="rounded border border-[#1F2633] bg-[#0B0E14] px-2.5 py-1 text-xs text-[#F3F4F6]">
              <span className="font-semibold">{hovered.day}</span>{' '}
              {String(hovered.hour).padStart(2, '0')}:00 ·{' '}
              <span className="font-semibold text-amber-300">{hovered.val}</span>/100
            </div>
          ) : (
            <div className="flex items-center gap-1.5 text-[11px] text-[#9CA3AF]">
              <span>Low</span>
              <div
                className="h-2.5 w-20 rounded-sm"
                style={{
                  background: 'linear-gradient(90deg, #4D7C5B 0%, #EAB308 50%, #DC2626 100%)',
                }}
              />
              <span>High</span>
            </div>
          )}
        </div>

        <div className="overflow-x-auto">
          <div className="min-w-[540px]">
            {/* Hour header 0..23 */}
            <div className="mb-1 grid grid-cols-[40px_repeat(24,minmax(0,1fr))] gap-1">
              <div />
              {Array.from({ length: 24 }, (_, h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => onSelectHour(selectedHour === h ? null : h)}
                  className={`text-center text-[10px] font-medium transition ${
                    selectedHour === h
                      ? 'font-bold text-sky-400'
                      : 'text-[#9CA3AF] hover:text-[#F3F4F6]'
                  }`}
                >
                  {h}
                </button>
              ))}
            </div>

            {/* 7 Day Rows */}
            <div className="space-y-1">
              {matrix.map((row) => (
                <div
                  key={row.day}
                  className="grid grid-cols-[40px_repeat(24,minmax(0,1fr))] items-center gap-1"
                >
                  <span className="text-xs font-medium text-[#9CA3AF]">{row.day}</span>
                  {row.hours.map((val, h) => {
                    const isSelectedCol = selectedHour === h
                    const isPeak = (h >= 7 && h <= 9) || (h >= 16 && h <= 19)
                    return (
                      <button
                        key={h}
                        type="button"
                        onMouseEnter={() => setHovered({ day: row.day, hour: h, val })}
                        onMouseLeave={() => setHovered(null)}
                        onClick={() => onSelectHour(selectedHour === h ? null : h)}
                        title={`${row.day} ${String(h).padStart(2, '0')}:00 — Congestion ${val}`}
                        style={{ backgroundColor: getHeatColor(val) }}
                        className={`h-7 w-full rounded-[3px] transition-transform hover:scale-110 hover:ring-1 hover:ring-white ${
                          isSelectedCol ? 'ring-2 ring-sky-400' : ''
                        } ${isPeak ? 'opacity-100' : 'opacity-90'}`}
                      />
                    )
                  })}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <p className="mt-4 text-xs text-[#9CA3AF]">
        Green = low congestion · Red = high. Peak windows 7–9AM, 4–7PM.
      </p>
    </div>
  )
}
