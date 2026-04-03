'use client'
import { useState, useEffect, useCallback } from 'react'
import { api, SolarData } from '@/services/api'

export function useSolarData() {
  const [data, setData] = useState<SolarData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)

  const fetchData = useCallback(async () => {
    try {
      const result = await api.getSolarCurrent()
      setData(result)
      setLastUpdated(new Date())
      setError(null)
    } catch (e: any) {
      setError(e.message || 'Failed to fetch solar data')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()

    // WebSocket for live updates
    const wsUrl = (process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000') + '/ws/live'
    let ws: WebSocket | null = null
    let retryTimeout: ReturnType<typeof setTimeout>

    const connect = () => {
      try {
        ws = new WebSocket(wsUrl)
        ws.onmessage = (e) => {
          try {
            const payload = JSON.parse(e.data)
            setData(payload)
            setLastUpdated(new Date())
          } catch {}
        }
        ws.onerror = () => {
          // Fall back to polling if WS fails
          retryTimeout = setTimeout(connect, 30000)
        }
        ws.onclose = () => {
          retryTimeout = setTimeout(connect, 30000)
        }
      } catch {
        retryTimeout = setTimeout(connect, 30000)
      }
    }

    connect()

    // Fallback polling every 5 minutes
    const poll = setInterval(fetchData, 5 * 60 * 1000)

    return () => {
      ws?.close()
      clearTimeout(retryTimeout)
      clearInterval(poll)
    }
  }, [fetchData])

  return { data, loading, error, lastUpdated, refetch: fetchData }
}
