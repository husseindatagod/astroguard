'use client'
import { useMemo } from 'react'
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import { SolarData } from '@/services/api'

interface Props { data: SolarData }

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null
  return (
    <div className="glass rounded-lg px-3 py-2 text-xs font-mono border border-nebula-600/20">
      <p className="text-white/40 mb-1">{label}</p>
      <p className="text-nebula-400">{payload[0]?.value?.toFixed(0)} km/s</p>
    </div>
  )
}

export default function SolarWindChart({ data }: Props) {
  const chartData = useMemo(() => {
    const series = data.solar_wind?.raw_series ?? []
    return series
      .filter((p: any) => p?.speed && p.speed > 0)
      .slice(-48)
      .map((p: any) => ({
        time: p.time_tag ? p.time_tag.slice(11, 16) : '',
        speed: Math.round(parseFloat(p.speed) || 0),
      }))
  }, [data])

  if (!chartData.length) {
    return (
      <div className="glass rounded-xl p-4 h-48 flex items-center justify-center">
        <span className="text-xs font-mono text-white/25">No wind data</span>
      </div>
    )
  }

  return (
    <div className="glass rounded-xl p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest">Solar Wind Speed — 6hr</h3>
        <span className="text-xs font-mono text-white/25">km/s</span>
      </div>
      <div className="h-40">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="windGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#4d82ff" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#4d82ff" stopOpacity={0} />
              </linearGradient>
            </defs>
            <XAxis
              dataKey="time"
              tick={{ fill: 'rgba(255,255,255,0.2)', fontSize: 10, fontFamily: 'var(--font-mono)' }}
              tickLine={false}
              axisLine={false}
              interval={7}
            />
            <YAxis
              tick={{ fill: 'rgba(255,255,255,0.2)', fontSize: 10, fontFamily: 'var(--font-mono)' }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ stroke: 'rgba(77,130,255,0.2)', strokeWidth: 1 }} />
            <ReferenceLine y={500} stroke="rgba(245,158,11,0.3)" strokeDasharray="3 3" />
            <ReferenceLine y={700} stroke="rgba(239,68,68,0.3)" strokeDasharray="3 3" />
            <Area
              type="monotone"
              dataKey="speed"
              stroke="#4d82ff"
              strokeWidth={1.5}
              fill="url(#windGrad)"
              dot={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
