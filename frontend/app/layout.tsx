import './globals.css'
import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Safebot',
  description: 'Safebot — safe, structured AI chat',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="app-root">
        {children}
      </body>
    </html>
  )
}
