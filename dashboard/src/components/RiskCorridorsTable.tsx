import React from 'react'
import { ArrowDownRight, ArrowUpRight, ShieldAlert } from 'lucide-react'
import type { CorridorRisk } from '../types'

interface RiskCorridorsTableProps {
  corridors: CorridorRisk[]
  onSelectCorridor: (corridor: CorridorRisk) => void
}

function getBadgeStyle(score: number): string {
  if (score >= 80) {
    return 'bg-red-500/20 text-red-400 border border-red-500/40'
  }
  if (score >= 65) {
    return 'bg-orange-500/20 text-orange-400 border border-orange-500/40'
  }
  return 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
}

export const RiskCorridorsTable: React.FC<RiskCorridorsTableProps> = ({
  corridors,
  onSelectCorridor,
}) => {
  return (
    <div className="flex flex-col rounded-lg border border-[#1F2633] bg-[#131722] p-5">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-red-400" />
          <div>
            <h3 className="text-base font-semibold text-[#F3F4F6]">Highest Risk Corridors</h3>
            <p className="text-xs text-[#9CA3AF]">
              Click any corridor row to open Targeted Intervention Plan
            </p>
          </div>
        </div>
        <span className="rounded bg-[#0B0E14] px-2 py-1 text-[11px] text-[#9CA3AF] border border-[#1F2633]">
          Composite 0–100 Index
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-[#1F2633] text-xs uppercase tracking-wider text-[#9CA3AF]">
              <th className="py-2.5 pr-3 font-medium">Street</th>
              <th className="py-2.5 px-3 font-medium">Borough</th>
              <th className="py-2.5 px-3 font-medium text-center">Risk Score</th>
              <th className="py-2.5 px-3 font-medium text-right">Incidents</th>
              <th className="py-2.5 pl-3 font-medium text-center">Trend</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1F2633]/70">
            {corridors.map((c) => (
              <tr
                key={c.location_id}
                onClick={() => onSelectCorridor(c)}
                className="cursor-pointer transition-colors hover:bg-[#1F2633]/50"
              >
                <td className="py-2.5 pr-3 font-medium text-[#F3F4F6]">{c.corridor_name}</td>
                <td className="py-2.5 px-3 text-[#9CA3AF]">{c.borough}</td>
                <td className="py-2.5 px-3 text-center">
                  <span
                    className={`inline-flex min-w-[44px] items-center justify-center rounded-md px-2 py-0.5 text-xs font-bold ${getBadgeStyle(
                      c.risk_score
                    )}`}
                  >
                    {Math.round(c.risk_score)}
                  </span>
                </td>
                <td className="py-2.5 px-3 text-right font-mono text-xs text-[#F3F4F6]">
                  {c.incidents_30d}
                </td>
                <td className="py-2.5 pl-3 text-center">
                  {c.trend === 'UP' ? (
                    <span
                      title="14-day risk rising"
                      className="inline-flex items-center gap-0.5 font-semibold text-red-400"
                    >
                      <ArrowUpRight className="h-4 w-4" />
                    </span>
                  ) : (
                    <span
                      title="14-day risk declining"
                      className="inline-flex items-center gap-0.5 font-semibold text-emerald-400"
                    >
                      <ArrowDownRight className="h-4 w-4" />
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
