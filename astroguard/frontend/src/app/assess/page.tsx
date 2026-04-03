'use client'
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import ReactMarkdown from 'react-markdown'
import Nav from '@/components/Nav'
import StarField from '@/components/StarField'
import RiskBreakdown from '@/components/RiskBreakdown'
import AgentTrace from '@/components/AgentTrace'
import { api, AssessmentResult, AssessmentRequest } from '@/services/api'

const ORBIT_TYPES = ['LEO', 'MEO', 'GEO', 'HEO', 'SSO', 'Molniya']
const SPACECRAFT_TYPES = [
  'Earth observation satellite',
  'Communications satellite',
  'Navigation satellite',
  'Scientific research satellite',
  'Weather satellite',
  'Military reconnaissance satellite',
  'Technology demonstration satellite',
  'Crewed spacecraft',
  'Space station module',
]

type Step = 'form' | 'loading' | 'result'

const LOADING_STAGES = [
  { label: 'Fetching live NOAA solar data...', agent: null },
  { label: 'Planner agent decomposing task...', agent: 'planner' },
  { label: 'Retriever running hybrid RAG...', agent: 'retriever' },
  { label: 'Solar analyst interpreting conditions...', agent: 'solar_analyst' },
  { label: 'Risk assessor scoring 5 dimensions...', agent: 'risk_assessor' },
  { label: 'Synthesizer generating advisory...', agent: 'synthesizer' },
]

function FormField({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div>
      <label className="block text-xs font-mono text-white/40 mb-1.5 uppercase tracking-wider">
        {label}
      </label>
      {children}
      {hint && <p className="text-xs text-white/20 mt-1">{hint}</p>}
    </div>
  )
}

export default function AssessPage() {
  const [step, setStep] = useState<Step>('form')
  const [loadingStage, setLoadingStage] = useState(0)
  const [result, setResult] = useState<AssessmentResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  const [form, setForm] = useState<AssessmentRequest>({
    mission_name: '',
    orbit_type: 'LEO',
    altitude_km: 550,
    inclination_deg: 53,
    spacecraft_type: 'Earth observation satellite',
    notes: '',
  })

  const set = (k: keyof AssessmentRequest) => (e: any) =>
    setForm(f => ({ ...f, [k]: e.target.type === 'number' ? parseFloat(e.target.value) || 0 : e.target.value }))

  const submit = async () => {
    if (!form.mission_name.trim()) return
    setStep('loading')
    setError(null)
    setLoadingStage(0)

    // Animate through loading stages
    const interval = setInterval(() => {
      setLoadingStage(s => Math.min(s + 1, LOADING_STAGES.length - 1))
    }, 1800)

    try {
      const res = await api.runAssessment(form)
      clearInterval(interval)
      setResult(res)
      setStep('result')
    } catch (e: any) {
      clearInterval(interval)
      // Safely extract error message as string
      const errorMsg = 
        typeof e.message === 'string' ? e.message :
        e.response?.data?.detail ? (typeof e.response.data.detail === 'string' ? e.response.data.detail : JSON.stringify(e.response.data.detail)) :
        'Assessment failed. Please check your inputs and try again.'
      setError(errorMsg)
      setStep('form')
    }
  }

  const reset = () => {
    setStep('form')
    setResult(null)
    setError(null)
    setLoadingStage(0)
  }

  return (
    <div className="min-h-screen relative">
      <StarField />
      <div className="scanline" />
      <Nav />

      <main className="relative z-10 max-w-5xl mx-auto px-6 pt-28 pb-20">
        <AnimatePresence mode="wait">

          {/* ─── Form ───────────────────────────────────────────── */}
          {step === 'form' && (
            <motion.div
              key="form"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
            >
              <div className="mb-10">
                <h1 className="font-display text-4xl font-semibold mb-3">
                  Mission Risk <span className="text-nebula-400 text-glow-nebula">Assessment</span>
                </h1>
                <p className="text-white/40 leading-relaxed">
                  Enter your satellite mission parameters. The 5-agent AI pipeline will assess risk
                  against current live solar weather conditions.
                </p>
              </div>

              {error && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="glass-critical rounded-xl p-4 mb-6 text-sm text-red-400 font-mono"
                >
                  {error}
                </motion.div>
              )}

              <div className="glass rounded-2xl p-8 space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <FormField label="Mission Name" hint="e.g. Sentinel-3A, Starlink-G7-F12">
                    <input
                      className="space-input"
                      placeholder="Enter mission name"
                      value={form.mission_name}
                      onChange={set('mission_name')}
                    />
                  </FormField>

                  <FormField label="Spacecraft Type">
                    <select className="space-input" value={form.spacecraft_type} onChange={set('spacecraft_type')}>
                      {SPACECRAFT_TYPES.map(t => <option key={t}>{t}</option>)}
                    </select>
                  </FormField>

                  <FormField label="Orbit Type">
                    <select className="space-input" value={form.orbit_type} onChange={set('orbit_type')}>
                      {ORBIT_TYPES.map(o => <option key={o}>{o}</option>)}
                    </select>
                  </FormField>

                  <FormField label="Altitude (km)" hint="LEO: 160–2000 km | MEO: 2000–35786 km | GEO: 35786 km">
                    <input
                      type="number"
                      className="space-input"
                      min={160}
                      max={100000}
                      step={10}
                      value={form.altitude_km}
                      onChange={set('altitude_km')}
                    />
                  </FormField>

                  <FormField label="Inclination (degrees)" hint="0° = equatorial, 90° = polar, 98.6° = SSO">
                    <input
                      type="number"
                      className="space-input"
                      min={0}
                      max={180}
                      step={0.1}
                      value={form.inclination_deg}
                      onChange={set('inclination_deg')}
                    />
                  </FormField>

                  <FormField label="Additional Notes (optional)" hint="Upcoming maneuvers, power constraints, etc.">
                    <input
                      className="space-input"
                      placeholder="e.g. Battery at 80%, orbit raise planned"
                      value={form.notes}
                      onChange={set('notes')}
                    />
                  </FormField>
                </div>

                {/* Orbit type quick descriptions */}
                <div className="pt-2 border-t border-white/5 grid grid-cols-3 md:grid-cols-6 gap-2">
                  {[
                    { o: 'LEO', alt: '160–2000', col: '#4d82ff' },
                    { o: 'SSO', alt: '400–1000', col: '#a78bfa' },
                    { o: 'MEO', alt: '2k–36k', col: '#f59e0b' },
                    { o: 'GEO', alt: '35,786', col: '#10b981' },
                    { o: 'HEO', alt: 'Elliptical', col: '#ec4899' },
                    { o: 'Molniya', alt: '40k apogee', col: '#f97316' },
                  ].map(({ o, alt, col }) => (
                    <button
                      key={o}
                      onClick={() => setForm(f => ({ ...f, orbit_type: o }))}
                      className="orbit-badge justify-center transition-all"
                      style={{
                        color: col,
                        borderColor: form.orbit_type === o ? col : `${col}30`,
                        background: form.orbit_type === o ? `${col}15` : 'transparent',
                      }}
                    >
                      {o}
                    </button>
                  ))}
                </div>

                <button
                  className="btn-primary w-full text-base py-3.5"
                  onClick={submit}
                  disabled={!form.mission_name.trim()}
                >
                  Run AI Assessment →
                </button>
              </div>
            </motion.div>
          )}

          {/* ─── Loading ─────────────────────────────────────────── */}
          {step === 'loading' && (
            <motion.div
              key="loading"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="flex flex-col items-center justify-center min-h-[60vh] text-center"
            >
              {/* Orbital animation */}
              <div className="relative w-32 h-32 mb-10">
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 6, repeat: Infinity, ease: 'linear' }}
                  className="absolute inset-0 rounded-full border border-nebula-600/30"
                />
                <motion.div
                  animate={{ rotate: -360 }}
                  transition={{ duration: 3, repeat: Infinity, ease: 'linear' }}
                  className="absolute inset-4 rounded-full border border-solar-500/30"
                />
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1.5, repeat: Infinity, ease: 'linear' }}
                  className="absolute inset-8 rounded-full border border-aurora-400/30"
                />
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="w-4 h-4 rounded-full bg-nebula-500"
                    style={{ boxShadow: '0 0 20px rgba(77,130,255,0.8)' }} />
                </div>
              </div>

              <h2 className="font-display text-2xl font-semibold mb-2">
                Analysing <span className="text-nebula-400">{form.mission_name}</span>
              </h2>
              <p className="text-white/30 text-sm mb-8">
                5-agent LangGraph pipeline running
              </p>

              <div className="w-full max-w-sm space-y-2">
                {LOADING_STAGES.map((stage, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0.2 }}
                    animate={{ opacity: i <= loadingStage ? 1 : 0.2 }}
                    className="flex items-center gap-3 text-sm"
                  >
                    <motion.div
                      animate={i < loadingStage ? { scale: [1, 1.2, 1] } : {}}
                      className="w-4 h-4 rounded-full border flex-shrink-0 flex items-center justify-center"
                      style={{
                        borderColor: i <= loadingStage ? '#4d82ff' : 'rgba(255,255,255,0.1)',
                        background: i < loadingStage ? '#4d82ff15' : 'transparent',
                      }}
                    >
                      {i < loadingStage && (
                        <span className="text-xs text-nebula-400">✓</span>
                      )}
                      {i === loadingStage && (
                        <motion.span
                          animate={{ opacity: [1, 0.3, 1] }}
                          transition={{ duration: 1, repeat: Infinity }}
                          className="w-1.5 h-1.5 rounded-full bg-nebula-400"
                        />
                      )}
                    </motion.div>
                    <span className={i <= loadingStage ? 'text-white/70' : 'text-white/20'}>
                      {stage.label}
                    </span>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}

          {/* ─── Result ──────────────────────────────────────────── */}
          {step === 'result' && result && (
            <motion.div
              key="result"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
            >
              <div className="flex items-start justify-between mb-8 flex-wrap gap-4">
                <div>
                  <h1 className="font-display text-3xl font-semibold mb-1">
                    {result.mission_name}
                  </h1>
                  <p className="text-white/35 font-mono text-sm">
                    {result.solar_snapshot?.kp != null && `Kp ${result.solar_snapshot.kp.toFixed(1)}`}
                    {result.solar_snapshot?.flare_class && ` · ${result.solar_snapshot.flare_class}-class flare`}
                    {result.solar_snapshot?.wind_speed && ` · ${Math.round(result.solar_snapshot.wind_speed)} km/s wind`}
                  </p>
                </div>
                <button onClick={reset} className="text-xs font-mono text-white/30 hover:text-white/60 transition-colors border border-white/10 px-4 py-2 rounded-lg">
                  ← New Assessment
                </button>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Left — advisory */}
                <div className="lg:col-span-2 space-y-6">
                  {/* Advisory */}
                  <div className="glass rounded-xl p-6">
                    <h2 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-4">
                      Mission Advisory
                    </h2>
                    <div className="prose prose-invert prose-sm max-w-none leading-relaxed text-white/70 space-y-3">
                      <ReactMarkdown>{result.advisory}</ReactMarkdown>
                    </div>
                  </div>

                  {/* Citations */}
                  {result.citations?.length > 0 && (
                    <div className="glass rounded-xl p-5">
                      <h2 className="text-xs font-mono text-white/35 uppercase tracking-widest mb-3">
                        Knowledge Base Citations
                      </h2>
                      <div className="space-y-3">
                        {result.citations.slice(0, 4).map((c, i) => (
                          <div key={i} className="flex gap-3 p-3 rounded-lg bg-white/3 border border-white/5">
                            <span className="text-xs font-mono text-nebula-400/60 flex-shrink-0 mt-0.5">
                              [{i + 1}]
                            </span>
                            <div>
                              <p className="text-xs font-semibold text-white/60 mb-0.5">{c.title}</p>
                              <p className="text-xs text-white/30 font-mono">{c.source}</p>
                              <p className="text-xs text-white/35 mt-1 line-clamp-2">{c.excerpt}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Right — scores + trace */}
                <div className="space-y-6">
                  <RiskBreakdown result={result} />
                  <AgentTrace trace={result.agent_trace} />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </div>
  )
}
