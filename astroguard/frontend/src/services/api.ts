import axios from 'axios'

const API = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  timeout: 120000,
  headers: { 'Content-Type': 'application/json' },
})

// ─── Error handler ────────────────────────────────────────────────────────────
API.interceptors.response.use(
  response => response,
  error => {
    // Extract readable error message from Pydantic or HTTP errors
    if (error.response?.data) {
      const data = error.response.data
      
      // Handle Pydantic validation errors (array of error objects)
      if (Array.isArray(data) && data[0]?.msg) {
        const messages = data.map((e: any) => {
          const field = e.loc?.join('.') || 'field'
          const msg = e.msg || 'invalid'
          return `${field}: ${msg}`
        })
        error.message = messages.join('; ')
      }
      // Handle FastAPI detail field
      else if (data.detail) {
        error.message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
      }
    }
    throw error
  }
)

// ─── Types ────────────────────────────────────────────────────────────────────

export interface SolarData {
  solar_wind: { density: number; speed: number; temperature: number; timestamp: string; raw_series: any[] }
  magnetic_field: { bz: number; bt: number; bx: number; by: number; timestamp: string; raw_series: any[] }
  kp_index: { kp: number; kp_fraction: number; timestamp: string; status: string; series: any[] }
  xray_flux: { flux: number; flare_class: string; timestamp: string; series: any[] }
  alerts: Array<{ product_id: string; issue_time: string; message: string; severity: string }>
  cme_events: Array<{ activity_id: string; start_time: string; note: string; speed_km_s: number; type: string }>
  fetched_at: string
}

export interface RiskDimension {
  score: number
  level: 'low' | 'moderate' | 'high' | 'critical'
  rationale: string
}

export interface RiskScores {
  radiation: RiskDimension
  atmospheric_drag: RiskDimension
  communications: RiskDimension
  navigation_gps: RiskDimension
  power_systems: RiskDimension
  overall_score: number
  overall_level: string
  immediate_actions: string[]
}

export interface Citation {
  title: string
  source: string
  excerpt: string
}

export interface AssessmentResult {
  mission_name: string
  overall_risk: 'low' | 'moderate' | 'high' | 'critical'
  confidence: number
  risk_scores: RiskScores
  advisory: string
  citations: Citation[]
  agent_trace: string[]
  solar_snapshot: { kp: number; flare_class: string; wind_speed: number; alert_count: number }
  assessment_id: number | null
}

export interface AssessmentRequest {
  mission_name: string
  orbit_type: string
  altitude_km: number
  inclination_deg: number
  spacecraft_type: string
  notes: string
}

export interface HistoryItem {
  id: number
  mission_name: string
  orbit_type: string
  altitude_km: number
  overall_risk: string
  confidence: number
  created_at: string
}

// ─── API calls ────────────────────────────────────────────────────────────────

export const api = {
  getSolarCurrent: () => API.get<SolarData>('/api/v1/solar/current').then(r => r.data),
  getAlerts: () => API.get<any[]>('/api/v1/solar/alerts').then(r => r.data),
  runAssessment: (req: AssessmentRequest) =>
    API.post<AssessmentResult>('/api/v1/assess', req).then(r => r.data),
  getHistory: (limit = 20) =>
    API.get<HistoryItem[]>(`/api/v1/history?limit=${limit}`).then(r => r.data),
  getAssessment: (id: number) =>
    API.get<AssessmentResult>(`/api/v1/history/${id}`).then(r => r.data),
  health: () => API.get('/health').then(r => r.data),
}

export default api
