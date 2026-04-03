'use client'
import { motion } from 'framer-motion'
import { AssessmentResult } from '@/services/api'

const RISK_CONFIG = {
  low:      { label: 'LOW',      color: '#10b981', glow: 'rgba(16,185,129,0.4)',  bg: 'rgba(16,185,129,0.08)'  },
  moderate: { label: 'MODERATE', color: '#f59e0b', glow: 'rgba(245,158,11,0.4)',  bg: 'rgba(245,158,11,0.08)'  },
  high:     { label: 'HIGH',     color: '#ef4444', glow: 'rgba(239,68,68,0.45)',  bg: 'rgba(239,68,68,0.08)'   },
  critical: { label: 'CRITICAL', color: '#dc2626', glow: 'rgba(220,38,38,0.5)',   bg: 'rgba(220,38,38,0.1)'    },
}

const DIMENSION_LABELS: Record<string, string> = {
  radiation:        'Radiation',
  atmospheric_drag: 'Atm. Drag',
  communications:   'Comms',
  navigation_gps:   'GPS/Nav',
  power_systems:    'Power',
}

interface Props { result: AssessmentResult }

function ScoreBar({ score, color }: { score: number; color: string }) {
  return (
    <div className="flex items-center gap-2 flex-1">
      <div className="flex-1 h-1.5 rounded-full bg-white/5 overflow-hidden">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: `${score * 10}%` }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
          className="h-full rounded-full"
          style={{ background: color }}
        />
      </div>
      <span className="text-xs font-mono w-5 text-right" style={{ color }}>
        {score}
      </span>
    </div>
  )
}

export default function RiskBreakdown({ result }: Props) {
  const cfg = RISK_CONFIG[result.overall_risk as keyof typeof RISK_CONFIG] ?? RISK_CONFIG.moderate
  const scores = result.risk_scores

  return (
    <div className="space-y-4">
      {/* Overall risk badge */}
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5 }}
        className="glass rounded-xl p-5 text-center border"
        style={{ borderColor: `${cfg.color}25`, boxShadow: `0 0 40px ${cfg.glow}` }}
      >
        <p className="text-xs font-mono text-white/35 mb-1 tracking-widest uppercase">Overall Mission Risk</p>
        <p className="font-display text-4xl font-bold" style={{ color: cfg.color }}>
          {cfg.label}
        </p>
        <p className="text-xs font-mono text-white/30 mt-1">
          Confidence: {Math.round(result.confidence * 100)}%
        </p>
      </motion.div>

      {/* 5 dimension breakdown */}
      <div className="glass rounded-xl p-4 space-y-3">
        <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-3">Risk Dimensions</h3>
        {Object.entries(DIMENSION_LABELS).map(([key, label], i) => {
          const dim = scores?.[key as keyof typeof scores] as any
          if (!dim) return null
          const dimCfg = RISK_CONFIG[dim.level as keyof typeof RISK_CONFIG] ?? RISK_CONFIG.moderate
          return (
            <motion.div
              key={key}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.07 }}
              className="flex items-center gap-3"
            >
              <span className="text-xs text-white/40 w-20 flex-shrink-0">{label}</span>
              <ScoreBar score={dim.score ?? 0} color={dimCfg.color} />
              <span className="text-xs font-mono w-16 text-right flex-shrink-0"
                style={{ color: dimCfg.color }}>
                {dim.level?.toUpperCase()}
              </span>
            </motion.div>
          )
        })}
      </div>

      {/* Immediate actions */}
      {scores?.immediate_actions?.length > 0 && (
        <div className="glass rounded-xl p-4">
          <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-3">Immediate Actions</h3>
          <div className="space-y-2">
            {scores.immediate_actions.map((action: string, i: number) => (
              <motion.div
                key={i}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.3 + i * 0.05 }}
                className="flex items-start gap-2"
              >
                <span className="text-nebula-400 text-xs mt-0.5 flex-shrink-0">→</span>
                <span className="text-xs text-white/60 leading-relaxed">{action}</span>
              </motion.div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
