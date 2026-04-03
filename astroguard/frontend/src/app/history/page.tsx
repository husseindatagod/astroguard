'use client'
import { useEffect, useState } from 'react'
import Link from 'next/link'
import { motion } from 'framer-motion'
import Nav from '@/components/Nav'
import StarField from '@/components/StarField'
import { api, HistoryItem } from '@/services/api'

const RISK_COLORS: Record<string, string> = {
  low: '#10b981', moderate: '#f59e0b', high: '#ef4444', critical: '#dc2626',
}

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getHistory()
      .then(setItems)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="min-h-screen relative">
      <StarField />
      <Nav />
      <main className="relative z-10 max-w-5xl mx-auto px-6 pt-28 pb-20">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mb-10">
          <h1 className="font-display text-4xl font-semibold mb-2">
            Assessment <span className="text-nebula-400 text-glow-nebula">History</span>
          </h1>
          <p className="text-white/35">All past mission risk assessments</p>
        </motion.div>

        {loading && (
          <div className="space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="glass rounded-xl h-20 shimmer" />
            ))}
          </div>
        )}

        {error && (
          <div className="glass-critical rounded-xl p-6 text-red-400 font-mono text-sm">{error}</div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="glass rounded-xl p-12 text-center">
            <p className="text-white/30 font-mono text-sm mb-4">No assessments yet</p>
            <Link href="/assess">
              <button className="btn-primary">Run your first assessment →</button>
            </Link>
          </div>
        )}

        {!loading && !error && items.length > 0 && (
          <div className="space-y-3">
            {items.map((item, i) => {
              const col = RISK_COLORS[item.overall_risk] ?? '#f59e0b'
              return (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.04 }}
                  className="glass rounded-xl p-5 flex items-center gap-5 hover:border-nebula-600/25 transition-all cursor-pointer"
                >
                  {/* Risk dot */}
                  <div className="w-10 h-10 rounded-full flex-shrink-0 flex items-center justify-center border"
                    style={{ borderColor: `${col}30`, background: `${col}12` }}>
                    <span className="text-xs font-mono font-bold" style={{ color: col }}>
                      {item.overall_risk?.slice(0, 3).toUpperCase()}
                    </span>
                  </div>

                  <div className="flex-1 min-w-0">
                    <p className="font-semibold text-white/85 truncate">{item.mission_name}</p>
                    <p className="text-xs font-mono text-white/30 mt-0.5">
                      {item.orbit_type} · {item.altitude_km} km · Confidence {Math.round(item.confidence * 100)}%
                    </p>
                  </div>

                  <div className="text-right flex-shrink-0">
                    <p className="text-xs font-mono text-white/30">
                      {new Date(item.created_at).toLocaleDateString()}
                    </p>
                    <p className="text-xs font-mono text-white/20">
                      {new Date(item.created_at).toLocaleTimeString()}
                    </p>
                  </div>

                  <Link href={`/history/${item.id}`}>
                    <span className="text-xs font-mono text-nebula-400/60 hover:text-nebula-400 transition-colors ml-2">
                      View →
                    </span>
                  </Link>
                </motion.div>
              )
            })}
          </div>
        )}
      </main>
    </div>
  )
}
