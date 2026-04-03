'use client'
import { motion } from 'framer-motion'
import { SolarData } from '@/services/api'

interface Props { data: SolarData }

const KP_LABELS: Record<string, { label: string; color: string; bg: string }> = {
  quiet:          { label: 'Quiet',          color: '#10b981', bg: 'rgba(16,185,129,0.1)' },
  unsettled:      { label: 'Unsettled',      color: '#84cc16', bg: 'rgba(132,204,22,0.1)' },
  active:         { label: 'Active',         color: '#f59e0b', bg: 'rgba(245,158,11,0.1)' },
  minor_storm:    { label: 'Minor Storm',    color: '#f97316', bg: 'rgba(249,115,22,0.1)' },
  moderate_storm: { label: 'Moderate Storm', color: '#ef4444', bg: 'rgba(239,68,68,0.1)' },
  strong_storm:   { label: 'Strong Storm',   color: '#dc2626', bg: 'rgba(220,38,38,0.12)' },
  extreme_storm:  { label: 'EXTREME',        color: '#dc2626', bg: 'rgba(220,38,38,0.18)' },
}

const FLARE_COLORS: Record<string, string> = {
  A: '#10b981', B: '#84cc16', C: '#f59e0b', M: '#f97316', X: '#dc2626',
}

function MetricCard({
  label, value, sub, color, delay = 0,
}: {
  label: string; value: string; sub?: string; color?: string; delay?: number
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay }}
      className="glass rounded-xl p-4 flex flex-col gap-1"
    >
      <span className="text-xs font-mono text-white/35 uppercase tracking-widest">{label}</span>
      <span className="text-2xl font-display font-semibold" style={{ color: color || 'white' }}>
        {value}
      </span>
      {sub && <span className="text-xs text-white/40">{sub}</span>}
    </motion.div>
  )
}

export default function SolarMetrics({ data }: Props) {
  const kp = data.kp_index?.kp ?? 0
  const kpStatus = data.kp_index?.status ?? 'quiet'
  const kpStyle = KP_LABELS[kpStatus] ?? KP_LABELS.quiet
  const flare = data.xray_flux?.flare_class ?? 'A'
  const flareColor = FLARE_COLORS[flare] ?? '#10b981'
  const speed = data.solar_wind?.speed ?? 0
  const bz = data.magnetic_field?.bz ?? 0
  const bzColor = bz < -10 ? '#ef4444' : bz < 0 ? '#f59e0b' : '#10b981'
  const alerts = data.alerts?.length ?? 0
  const cmes = data.cme_events?.length ?? 0

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="font-display text-lg font-semibold text-white/80">Live Conditions</h2>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-aurora-400 animate-pulse-slow" />
          <span className="text-xs font-mono text-white/35">NOAA LIVE</span>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
        <MetricCard
          label="Kp Index"
          value={kp.toFixed(1)}
          sub={kpStyle.label}
          color={kpStyle.color}
          delay={0}
        />
        <MetricCard
          label="Solar Flare"
          value={`${flare}-class`}
          sub={`Flux: ${data.xray_flux?.flux?.toExponential(1) ?? '—'}`}
          color={flareColor}
          delay={0.05}
        />
        <MetricCard
          label="Solar Wind"
          value={`${Math.round(speed)} km/s`}
          sub={`Density: ${data.solar_wind?.density?.toFixed(1) ?? '—'} n/cm³`}
          color={speed > 700 ? '#ef4444' : speed > 500 ? '#f59e0b' : '#10b981'}
          delay={0.1}
        />
        <MetricCard
          label="Bz Field"
          value={`${bz >= 0 ? '+' : ''}${bz.toFixed(1)} nT`}
          sub={bz < -5 ? 'Southward — storm risk' : 'Northward — stable'}
          color={bzColor}
          delay={0.15}
        />
        <MetricCard
          label="Active Alerts"
          value={String(alerts)}
          sub="NOAA watches/warnings"
          color={alerts > 2 ? '#ef4444' : alerts > 0 ? '#f59e0b' : '#10b981'}
          delay={0.2}
        />
        <MetricCard
          label="CME Events"
          value={String(cmes)}
          sub="Last 7 days"
          color={cmes > 3 ? '#ef4444' : cmes > 1 ? '#f59e0b' : '#10b981'}
          delay={0.25}
        />
      </div>
    </div>
  )
}
