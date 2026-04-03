'use client'
import { motion } from 'framer-motion'
import Link from 'next/link'
import Nav from '@/components/Nav'
import StarField from '@/components/StarField'
import SolarMetrics from '@/components/SolarMetrics'
import SolarWindChart from '@/components/SolarWindChart'
import AlertFeed from '@/components/AlertFeed'
import { useSolarData } from '@/hooks/useSolarData'

function SkeletonCard({ h = 'h-32' }: { h?: string }) {
  return <div className={`glass rounded-xl ${h} shimmer`} />
}

export default function DashboardPage() {
  const { data, loading, error, lastUpdated } = useSolarData()

  return (
    <div className="min-h-screen relative">
      <StarField />
      <div className="scanline" />
      <Nav />

      <main className="relative z-10 max-w-7xl mx-auto px-6 pt-28 pb-20">
        {/* Hero */}
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
          className="mb-12"
        >
          <div className="flex items-center gap-2 mb-4">
            <span className="w-2 h-2 rounded-full bg-aurora-400 animate-pulse-slow" />
            <span className="font-mono text-xs text-white/30 tracking-widest uppercase">
              System Online — NOAA / NASA DONKI
            </span>
          </div>
          <h1 className="font-display text-5xl md:text-6xl font-semibold leading-tight mb-4">
            Space Weather{' '}
            <span className="text-nebula-400 text-glow-nebula">Intelligence</span>
          </h1>
          <p className="text-white/40 text-lg max-w-2xl leading-relaxed">
            Real-time solar monitoring and autonomous AI risk assessment for satellite mission operators.
            Powered by a 5-agent LangGraph pipeline with live NOAA data.
          </p>

          <div className="flex items-center gap-4 mt-6">
            <Link href="/assess">
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                className="btn-primary flex items-center gap-2"
              >
                <svg viewBox="0 0 16 16" fill="none" className="w-4 h-4">
                  <circle cx="8" cy="8" r="3" fill="currentColor" />
                  <path d="M8 1v2M8 13v2M1 8h2M13 8h2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                </svg>
                Assess a Mission
              </motion.button>
            </Link>
            {lastUpdated && (
              <span className="font-mono text-xs text-white/25">
                Updated {lastUpdated.toLocaleTimeString()}
              </span>
            )}
          </div>
        </motion.div>

        {/* Main grid */}
        {error ? (
          <div className="glass-critical rounded-xl p-8 text-center">
            <p className="text-red-400 font-mono text-sm mb-2">Connection Error</p>
            <p className="text-white/40 text-xs">{error}</p>
            <p className="text-white/25 text-xs mt-2">Ensure the backend is running at {process.env.NEXT_PUBLIC_API_URL}</p>
          </div>
        ) : loading || !data ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-6">
              <SkeletonCard h="h-56" />
              <SkeletonCard h="h-48" />
            </div>
            <div className="space-y-6">
              <SkeletonCard h="h-64" />
              <SkeletonCard h="h-40" />
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left — metrics + chart */}
            <div className="lg:col-span-2 space-y-6">
              <SolarMetrics data={data} />
              <SolarWindChart data={data} />

              {/* Kp series mini-chart info */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 }}
                className="glass rounded-xl p-4"
              >
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest">
                    Geomagnetic Activity — Kp
                  </h3>
                  <span className="font-mono text-xs" style={{
                    color: data.kp_index?.kp >= 6 ? '#ef4444'
                      : data.kp_index?.kp >= 4 ? '#f59e0b' : '#10b981'
                  }}>
                    Kp {data.kp_index?.kp?.toFixed(1)}
                  </span>
                </div>
                <div className="flex items-end gap-1 h-16">
                  {(data.kp_index?.series ?? []).slice(-16).map((entry: any, i: number) => {
                    const kp = parseFloat(entry[1] || entry[2] || 0)
                    const h = Math.max(4, (kp / 9) * 100)
                    const col = kp >= 6 ? '#ef4444' : kp >= 4 ? '#f59e0b' : '#10b981'
                    return (
                      <div key={i} className="flex-1 rounded-t transition-all" style={{
                        height: `${h}%`, background: col, opacity: 0.6 + i * 0.025,
                      }} />
                    )
                  })}
                </div>
              </motion.div>
            </div>

            {/* Right — alerts + CTA */}
            <div className="space-y-6">
              <AlertFeed data={data} />

              {/* Magnetic field card */}
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.35 }}
                className="glass rounded-xl p-4"
              >
                <h3 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-3">
                  Interplanetary Magnetic Field
                </h3>
                <div className="grid grid-cols-2 gap-3 text-center">
                  {[
                    { label: 'Bz', val: data.magnetic_field?.bz, unit: 'nT' },
                    { label: 'Bt', val: data.magnetic_field?.bt, unit: 'nT' },
                    { label: 'Bx', val: data.magnetic_field?.bx, unit: 'nT' },
                    { label: 'By', val: data.magnetic_field?.by, unit: 'nT' },
                  ].map(({ label, val, unit }) => {
                    const v = val ?? 0
                    const col = label === 'Bz' && v < -5 ? '#ef4444'
                      : label === 'Bz' && v < 0 ? '#f59e0b' : 'rgba(255,255,255,0.6)'
                    return (
                      <div key={label} className="bg-white/3 rounded-lg p-2">
                        <p className="text-xs font-mono text-white/30">{label}</p>
                        <p className="font-mono text-sm font-semibold" style={{ color: col }}>
                          {v >= 0 ? '+' : ''}{v.toFixed(1)}
                        </p>
                        <p className="text-xs font-mono text-white/20">{unit}</p>
                      </div>
                    )
                  })}
                </div>
                {data.magnetic_field?.bz < -10 && (
                  <p className="text-xs text-red-400/80 mt-3 font-mono text-center">
                    ⚠ Strong southward Bz — geomagnetic storm likely
                  </p>
                )}
              </motion.div>

              {/* Assess CTA */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: 0.5 }}
                className="glass rounded-xl p-5 border border-nebula-600/15 text-center"
              >
                <p className="font-display text-base font-semibold text-white/80 mb-1">
                  Ready to assess a mission?
                </p>
                <p className="text-xs text-white/35 mb-4 leading-relaxed">
                  Run the full 5-agent AI pipeline against current solar conditions
                </p>
                <Link href="/assess">
                  <button className="btn-primary w-full text-sm">
                    Launch Assessment →
                  </button>
                </Link>
              </motion.div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
