'use client'

import Link from 'next/link'

export default function Sidebar() {
  return (
    <aside className="w-64 bg-[#1A1A1A] p-4 h-screen fixed">
      <h1 className="text-3xl font-bold mb-6 text-white font-sans">BetaBLU</h1>
      <nav className="space-y-4">
        <Link href="/dashboard" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          General Chat
        </Link>
        <Link href="/dashboard/coding" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          Codespace Room
        </Link>
        <Link href="/dashboard/research" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          Research Space
        </Link>
        <Link href="/dashboard/agents" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          AI Agent Builder
        </Link>
        <Link href="/dashboard/content" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          Content Creation
        </Link>
        <Link href="/subscribe" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          Upgrade to Premium
        </Link>
        <Link href="/auth/logout" className="block p-2 rounded-3xl hover:bg-[#2D2D2A] text-white">
          Logout
        </Link>
      </nav>
    </aside>
  )
}