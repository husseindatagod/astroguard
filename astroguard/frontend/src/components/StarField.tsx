'use client'
import { useEffect, useRef } from 'react'

interface Star {
  x: number; y: number; z: number
  px: number; py: number
  size: number; opacity: number; speed: number
  color: string
}

const STAR_COLORS = [
  'rgba(255,255,255,',
  'rgba(180,210,255,',
  'rgba(255,240,200,',
  'rgba(150,180,255,',
]

export default function StarField() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!

    let animId: number
    let w = window.innerWidth
    let h = window.innerHeight
    const COUNT = 320
    const stars: Star[] = []

    const resize = () => {
      w = window.innerWidth
      h = window.innerHeight
      canvas.width = w
      canvas.height = h
    }

    const initStar = (s: Star) => {
      s.x = (Math.random() - 0.5) * w * 2
      s.y = (Math.random() - 0.5) * h * 2
      s.z = Math.random() * w
      s.px = 0; s.py = 0
      s.size = Math.random() * 1.4 + 0.2
      s.opacity = Math.random() * 0.7 + 0.3
      s.speed = Math.random() * 0.4 + 0.05
      s.color = STAR_COLORS[Math.floor(Math.random() * STAR_COLORS.length)]
    }

    for (let i = 0; i < COUNT; i++) {
      const s: Star = {} as Star
      initStar(s)
      stars.push(s)
    }

    // Nebula blobs
    const drawNebula = () => {
      // Far nebula 1 — blue/purple
      const g1 = ctx.createRadialGradient(w * 0.15, h * 0.2, 0, w * 0.15, h * 0.2, w * 0.35)
      g1.addColorStop(0, 'rgba(50, 60, 160, 0.07)')
      g1.addColorStop(0.5, 'rgba(30, 40, 120, 0.04)')
      g1.addColorStop(1, 'transparent')
      ctx.fillStyle = g1
      ctx.fillRect(0, 0, w, h)

      // Far nebula 2 — teal
      const g2 = ctx.createRadialGradient(w * 0.8, h * 0.7, 0, w * 0.8, h * 0.7, w * 0.3)
      g2.addColorStop(0, 'rgba(20, 80, 80, 0.07)')
      g2.addColorStop(1, 'transparent')
      ctx.fillStyle = g2
      ctx.fillRect(0, 0, w, h)

      // Solar glow — top right
      const g3 = ctx.createRadialGradient(w * 0.88, h * 0.06, 0, w * 0.88, h * 0.06, w * 0.25)
      g3.addColorStop(0, 'rgba(245, 158, 11, 0.06)')
      g3.addColorStop(1, 'transparent')
      ctx.fillStyle = g3
      ctx.fillRect(0, 0, w, h)
    }

    let t = 0
    const draw = () => {
      t += 0.3
      ctx.clearRect(0, 0, w, h)
      ctx.fillStyle = '#020408'
      ctx.fillRect(0, 0, w, h)

      drawNebula()

      const cx = w / 2
      const cy = h / 2

      for (const s of stars) {
        s.z -= s.speed

        if (s.z <= 0) {
          initStar(s)
          continue
        }

        const sx = (s.x / s.z) * w + cx
        const sy = (s.y / s.z) * h + cy

        if (sx < 0 || sx > w || sy < 0 || sy > h) {
          initStar(s)
          continue
        }

        const size = (1 - s.z / w) * s.size * 2.5
        const alpha = (1 - s.z / w) * s.opacity

        // Trail
        if (s.px && s.py) {
          ctx.beginPath()
          ctx.moveTo(s.px, s.py)
          ctx.lineTo(sx, sy)
          ctx.strokeStyle = `${s.color}${(alpha * 0.4).toFixed(2)})`
          ctx.lineWidth = size * 0.4
          ctx.stroke()
        }

        // Star dot
        ctx.beginPath()
        ctx.arc(sx, sy, Math.max(0.3, size), 0, Math.PI * 2)
        ctx.fillStyle = `${s.color}${alpha.toFixed(2)})`
        ctx.fill()

        s.px = sx
        s.py = sy
      }

      // Subtle scanline overlay
      for (let y = 0; y < h; y += 3) {
        ctx.fillStyle = 'rgba(0,0,0,0.04)'
        ctx.fillRect(0, y, w, 1)
      }

      animId = requestAnimationFrame(draw)
    }

    resize()
    window.addEventListener('resize', resize)
    draw()

    return () => {
      cancelAnimationFrame(animId)
      window.removeEventListener('resize', resize)
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      id="star-canvas"
      style={{ position: 'fixed', inset: 0, zIndex: 0, pointerEvents: 'none' }}
    />
  )
}
