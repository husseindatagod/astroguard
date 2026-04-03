import type { Metadata } from 'next'
import { Playfair_Display, DM_Sans, JetBrains_Mono } from 'next/font/google'
import './globals.css'

const playfair = Playfair_Display({
  subsets: ['latin'],
  variable: '--font-display',
  display: 'swap',
})

const dmSans = DM_Sans({
  subsets: ['latin'],
  variable: '--font-body',
  display: 'swap',
})

const jetbrains = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--font-mono',
  display: 'swap',
})

export const metadata: Metadata = {
  title: 'AstroGuard — Space Weather Mission Risk Intelligence',
  description:
    'Real-time AI-powered space weather monitoring and satellite mission risk assessment. Multi-agent LangGraph pipeline with live NOAA data.',
  keywords: ['space weather', 'satellite', 'mission risk', 'solar flare', 'AI', 'LangGraph'],
  openGraph: {
    title: 'AstroGuard',
    description: 'Autonomous Space Weather Mission Risk Intelligence',
    type: 'website',
  },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${playfair.variable} ${dmSans.variable} ${jetbrains.variable}`}>
      <body className="bg-void text-white antialiased font-body">{children}</body>
    </html>
  )
}
