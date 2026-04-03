'use client'
import { motion } from 'framer-motion'

const AGENT_META: Record<string, { label: string; desc: string; color: string }> = {
  planner:       { label: 'Planner',       desc: 'Decomposed mission into analysis subtasks', color: '#4d82ff' },
  retriever:     { label: 'Retriever',     desc: 'Hybrid RAG — pgvector + BM25 search',       color: '#a78bfa' },
  solar_analyst: { label: 'Solar Analyst', desc: 'Interpreted live NOAA/NASA data',           color: '#f59e0b' },
  risk_assessor: { label: 'Risk Assessor', desc: 'Scored 5 risk dimensions',                  color: '#ef4444' },
  synthesizer:   { label: 'Synthesizer',   desc: 'Generated mission advisory',                color: '#10b981' },
}

interface Props { trace: string[] }

export default function AgentTrace({ trace }: Props) {
  return (
    <div className="glass rounded-xl p-4">
      <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-4">Agent Pipeline</h3>
      <div className="relative">
        {/* Connecting line */}
        <div className="absolute left-3 top-3 bottom-3 w-px bg-white/5" />

        <div className="space-y-3">
          {trace.map((agentKey, i) => {
            const meta = AGENT_META[agentKey]
            if (!meta) return null
            return (
              <motion.div
                key={agentKey}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.1 }}
                className="flex items-center gap-3 relative pl-8"
              >
                {/* Node dot */}
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: i * 0.1, type: 'spring', stiffness: 300 }}
                  className="absolute left-0 w-6 h-6 rounded-full flex items-center justify-center border"
                  style={{
                    background: `${meta.color}15`,
                    borderColor: `${meta.color}40`,
                    boxShadow: `0 0 10px ${meta.color}30`,
                  }}
                >
                  <span className="text-xs font-mono font-bold" style={{ color: meta.color }}>
                    {i + 1}
                  </span>
                </motion.div>

                <div>
                  <p className="text-sm font-medium" style={{ color: meta.color }}>{meta.label}</p>
                  <p className="text-xs text-white/35">{meta.desc}</p>
                </div>

                {/* Done checkmark */}
                <motion.span
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.1 + 0.3 }}
                  className="ml-auto text-xs"
                  style={{ color: meta.color }}
                >
                  ✓
                </motion.span>
              </motion.div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
