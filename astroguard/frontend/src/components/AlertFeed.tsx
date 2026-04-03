'use client'
import { motion, AnimatePresence } from 'framer-motion'
import { SolarData } from '@/services/api'

const SEV_CONFIG: Record<string, { label: string; color: string; dot: string }> = {
  extreme:  { label: 'EXTREME',  color: '#dc2626', dot: '#dc2626' },
  high:     { label: 'HIGH',     color: '#ef4444', dot: '#ef4444' },
  moderate: { label: 'MOD',      color: '#f59e0b', dot: '#f59e0b' },
  low:      { label: 'LOW',      color: '#10b981', dot: '#10b981' },
}

interface Props { data: SolarData }

export default function AlertFeed({ data }: Props) {
  const alerts = data.alerts ?? []
  const cmes = data.cme_events ?? []

  return (
    <div className="glass rounded-xl p-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest">Active Alerts</h3>
        {alerts.length > 0 && (
          <span className="orbit-badge text-red-400 border-red-500/30 bg-red-500/10">
            <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse" />
            {alerts.length} active
          </span>
        )}
      </div>

      <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
        <AnimatePresence>
          {alerts.length === 0 && cmes.length === 0 && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="text-center py-6"
            >
              <div className="w-8 h-8 rounded-full bg-aurora-500/10 flex items-center justify-center mx-auto mb-2">
                <span className="text-aurora-400 text-lg">✓</span>
              </div>
              <p className="text-xs font-mono text-white/25">No active alerts</p>
            </motion.div>
          )}

          {alerts.slice(0, 5).map((alert, i) => {
            const sev = SEV_CONFIG[alert.severity] ?? SEV_CONFIG.low
            return (
              <motion.div
                key={alert.product_id || i}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className="flex gap-3 p-3 rounded-lg"
                style={{ background: `${sev.dot}08`, border: `1px solid ${sev.dot}20` }}
              >
                <span className="w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 animate-pulse"
                  style={{ background: sev.dot }} />
                <div className="min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-mono font-semibold" style={{ color: sev.color }}>
                      {sev.label}
                    </span>
                    <span className="text-xs font-mono text-white/20">
                      {alert.issue_time?.slice(0, 16) ?? ''}
                    </span>
                  </div>
                  <p className="text-xs text-white/50 leading-relaxed line-clamp-2">
                    {alert.message?.slice(0, 140) ?? ''}
                  </p>
                </div>
              </motion.div>
            )
          })}

          {cmes.slice(0, 3).map((cme, i) => (
            <motion.div
              key={cme.activity_id || i}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: (alerts.length + i) * 0.05 }}
              className="flex gap-3 p-3 rounded-lg border border-solar-500/15"
              style={{ background: 'rgba(245,158,11,0.06)' }}
            >
              <span className="w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 bg-solar-400" />
              <div className="min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-mono font-semibold text-solar-400">CME</span>
                  <span className="text-xs font-mono text-white/20">{cme.start_time?.slice(0, 16) ?? ''}</span>
                  {cme.speed_km_s > 0 && (
                    <span className="text-xs font-mono text-white/30">{Math.round(cme.speed_km_s)} km/s</span>
                  )}
                </div>
                <p className="text-xs text-white/50 line-clamp-1">{cme.note || `Type ${cme.type} CME`}</p>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  )
}
