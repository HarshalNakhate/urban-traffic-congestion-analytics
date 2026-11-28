import React from 'react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ResourceHistoryPoint } from '../types'

interface DeploymentHistoryChartProps {
  data: ResourceHistoryPoint[]
  selectedBorough: string
}

export const DeploymentHistoryChart: React.FC<DeploymentHistoryChartProps> = ({
  data,
  selectedBorough,
}) => {
  return (
    <div className="flex flex-col rounded-lg border border-[#1F2633] bg-[#131722] p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-base font-semibold text-[#F3F4F6]">Resource Deployment History</h3>
          <p className="text-xs text-[#9CA3AF]">
            14-day active field unit count ({selectedBorough === 'All' ? 'Citywide' : selectedBorough})
          </p>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 16, left: -16, bottom: 4 }}>
            <CartesianGrid stroke="#1F2633" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="label"
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              axisLine={{ stroke: '#1F2633' }}
              tickLine={false}
            />
            <YAxis
              domain={[0, 8]}
              ticks={[0, 2, 4, 6, 8]}
              stroke="#9CA3AF"
              tick={{ fill: '#9CA3AF', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              label={{
                value: 'Active units',
                angle: -90,
                position: 'insideLeft',
                offset: 22,
                style: { fill: '#9CA3AF', fontSize: 11 },
              }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0B0E14',
                borderColor: '#1F2633',
                borderRadius: 8,
                color: '#F3F4F6',
                fontSize: 12,
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: 12, paddingTop: 8 }}
              iconType="circle"
            />
            <Line
              type="monotone"
              dataKey="officers"
              name="Officers"
              stroke="#38BDF8"
              strokeWidth={2.4}
              dot={{ r: 3.5, fill: '#38BDF8', strokeWidth: 0 }}
              activeDot={{ r: 5 }}
            />
            <Line
              type="monotone"
              dataKey="signal_units"
              name="Signal Units"
              stroke="#C084FC"
              strokeWidth={2.4}
              dot={{ r: 3.5, fill: '#C084FC', strokeWidth: 0 }}
              activeDot={{ r: 5 }}
            />
            <Line
              type="monotone"
              dataKey="vms_boards"
              name="VMS Boards"
              stroke="#4ADE80"
              strokeWidth={2.4}
              dot={{ r: 3.5, fill: '#4ADE80', strokeWidth: 0 }}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
