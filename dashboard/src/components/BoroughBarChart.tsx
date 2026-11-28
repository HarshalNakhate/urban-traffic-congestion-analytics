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
import type { BoroughCongestion } from '../types'

interface BoroughBarChartProps {
  data: BoroughCongestion[]
  selectedBorough: string
  selectedHour: number | null
  onSelectBorough: (borough: string) => void
}

export const BoroughBarChart: React.FC<BoroughBarChartProps> = ({
  data,
  selectedBorough,
  selectedHour,
  onSelectBorough,
}) => {
  const chartData = data.map((b) => {
    const score =
      selectedHour !== null
        ? (b.hourly_avg[String(selectedHour)] ?? b.avg_congestion)
        : b.avg_congestion
    return {
      borough: b.borough,
      score,
      peak: b.peak_congestion,
      speed: b.avg_speed_mph,
      color: b.color,
    }
  })

  return (
    <div className="flex flex-col rounded-lg border border-[#1F2633] bg-[#131722] p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-base font-semibold text-[#F3F4F6]">Congestion by Borough</h3>
          <p className="text-xs text-[#9CA3AF]">
            {selectedHour !== null
              ? `Mean congestion score at ${String(selectedHour).padStart(2, '0')}:00 · Click bar to filter`
              : '12-month avg congestion score (0–100) · Click bar to filter'}
          </p>
        </div>
        {selectedBorough !== 'All' && (
          <button
            type="button"
            onClick={() => onSelectBorough('All')}
            className="rounded border border-[#1F2633] bg-[#0B0E14] px-2 py-1 text-xs text-sky-400 hover:border-sky-500/50"
          >
            Reset ({selectedBorough})
          </button>
        )}
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 10, right: 12, left: -12, bottom: 4 }}>
            <CartesianGrid stroke="#1F2633" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="borough"
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 12 }}
              axisLine={{ stroke: '#1F2633' }}
              tickLine={false}
            />
            <YAxis
              domain={[0, 100]}
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 12 }}
              axisLine={false}
              tickLine={false}
              label={{
                value: 'Avg congestion score',
                angle: -90,
                position: 'insideLeft',
                offset: 20,
                style: { fill: '#9CA3AF', fontSize: 11 },
              }}
            />
            <Tooltip
              cursor={{ fill: 'rgba(255,255,255,0.03)' }}
              contentStyle={{
                backgroundColor: '#0B0E14',
                borderColor: '#1F2633',
                borderRadius: 8,
                color: '#F3F4F6',
                fontSize: 12,
              }}
              formatter={(value: number, _name, item) => [
                `${value} / 100 (Peak: ${item.payload.peak}, Avg Speed: ${item.payload.speed} mph)`,
                'Congestion',
              ]}
            />
            <Bar
              dataKey="score"
              radius={[6, 6, 0, 0]}
              maxBarSize={54}
              onClick={(entry) => {
                if (entry?.borough) {
                  onSelectBorough(selectedBorough === entry.borough ? 'All' : entry.borough)
                }
              }}
              className="cursor-pointer"
            >
              {chartData.map((entry) => {
                const dimmed = selectedBorough !== 'All' && selectedBorough !== entry.borough
                return (
                  <Cell
                    key={entry.borough}
                    fill={entry.color}
                    fillOpacity={dimmed ? 0.3 : 0.92}
                    stroke={selectedBorough === entry.borough ? '#F3F4F6' : 'none'}
                    strokeWidth={selectedBorough === entry.borough ? 1.5 : 0}
                  />
                )
              })}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
