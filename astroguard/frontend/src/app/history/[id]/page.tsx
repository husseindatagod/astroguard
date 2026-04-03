'use client'
import { useEffect, useState } from 'react'
import Link from 'next/link'
import { motion } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import Nav from '@/components/Nav'
import StarField from '@/components/StarField'
import RiskBreakdown from '@/components/RiskBreakdown'
import AgentTrace from '@/components/AgentTrace'
import { api, AssessmentResult } from '@/services/api'

export default function AssessmentDetailPage({ params }: { params: { id: string } }) {
  const [data, setData] = useState<AssessmentResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getAssessment(parseInt(params.id))
      .then(setData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [params.id])

  return (
    <div className="min-h-screen relative">
      <StarField />
      <Nav />
      <main className="relative z-10 max-w-5xl mx-auto px-6 pt-28 pb-20">
        <div className="mb-6">
          <Link href="/history">
            <span className="text-xs font-mono text-white/30 hover:text-white/60 transition-colors">
              ← History
            </span>
          </Link>
        </div>

        {loading && <div className="glass rounded-xl h-64 shimmer" />}

        {error && (
          <div className="glass-critical rounded-xl p-6 text-red-400 font-mono text-sm">{error}</div>
        )}

        {data && (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <div className="mb-8">
              <h1 className="font-display text-3xl font-semibold mb-1">{data.mission_name}</h1>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 space-y-6">
                <div className="glass rounded-xl p-6">
                  <h2 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-4">Advisory</h2>
                  <div className="prose prose-invert prose-sm max-w-none text-white/70 space-y-3">
                    <ReactMarkdown>{data.advisory}</ReactMarkdown>
                  </div>
                </div>

                {data.citations?.length > 0 && (
                  <div className="glass rounded-xl p-5">
                    <h2 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-3">Citations</h2>
                    <div className="space-y-3">
                      {data.citations.slice(0, 4).map((c: any, i: number) => (
                        <div key={i} className="flex gap-3 p-3 rounded-lg bg-white/3 border border-white/5">
                          <span className="text-xs font-mono text-nebula-400/60 flex-shrink-0">[{i + 1}]</span>
                          <div>
                            <p className="text-xs font-semibold text-white/60">{c.title}</p>
                            <p className="text-xs text-white/30 font-mono">{c.source}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="space-y-6">
                <RiskBreakdown result={data} />
                <AgentTrace trace={data.agent_trace} />
              </div>
            </div>
          </motion.div>
        )}
      </main>
    </div>
  )
}
