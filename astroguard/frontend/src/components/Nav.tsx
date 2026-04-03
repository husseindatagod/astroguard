'use client'
import { useState, useEffect } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { motion, AnimatePresence } from 'framer-motion'

const NAV_ITEMS = [
  { href: '/', label: 'Dashboard' },
  { href: '/assess', label: 'Assess Mission' },
  { href: '/history', label: 'History' },
]

export default function Nav() {
  const pathname = usePathname()
  const [scrolled, setScrolled] = useState(false)
  const [time, setTime] = useState('')

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20)
    window.addEventListener('scroll', onScroll)
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  useEffect(() => {
    const update = () => setTime(new Date().toUTCString().slice(17, 25) + ' UTC')
    update()
    const t = setInterval(update, 1000)
    return () => clearInterval(t)
  }, [])

  return (
    <motion.header
      initial={{ y: -80, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-500 ${
        scrolled ? 'glass border-b border-nebula-600/10' : 'bg-transparent'
      }`}
    >
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-3 group">
          <div className="relative w-8 h-8">
            <svg viewBox="0 0 32 32" fill="none" className="w-full h-full">
              <circle cx="16" cy="16" r="6" fill="none" stroke="#4d82ff" strokeWidth="1.5"/>
              <ellipse cx="16" cy="16" rx="14" ry="6" fill="none" stroke="#4d82ff" strokeWidth="1" strokeOpacity="0.4" transform="rotate(-20 16 16)"/>
              <ellipse cx="16" cy="16" rx="14" ry="6" fill="none" stroke="#4d82ff" strokeWidth="1" strokeOpacity="0.2" transform="rotate(40 16 16)"/>
              <circle cx="16" cy="16" r="2.5" fill="#4d82ff"/>
              <circle cx="16" cy="4" r="1.5" fill="#f59e0b"/>
            </svg>
            <div className="absolute inset-0 rounded-full opacity-0 group-hover:opacity-100 transition-opacity"
              style={{ boxShadow: '0 0 16px rgba(77,130,255,0.5)' }} />
          </div>
          <span className="font-display text-lg font-semibold tracking-wide text-white group-hover:text-glow-nebula transition-all">
            AstroGuard
          </span>
        </Link>

        {/* Nav links */}
        <nav className="hidden md:flex items-center gap-1">
          {NAV_ITEMS.map(item => {
            const active = pathname === item.href
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`relative px-4 py-2 text-sm rounded-lg transition-all duration-200 ${
                  active
                    ? 'text-white'
                    : 'text-white/40 hover:text-white/80'
                }`}
              >
                {active && (
                  <motion.div
                    layoutId="nav-active"
                    className="absolute inset-0 rounded-lg glass border border-nebula-600/20"
                    transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                  />
                )}
                <span className="relative z-10">{item.label}</span>
              </Link>
            )
          })}
        </nav>

        {/* UTC Clock */}
        <div className="font-mono text-xs text-white/30 hidden md:block">
          {time}
        </div>
      </div>
    </motion.header>
  )
}
