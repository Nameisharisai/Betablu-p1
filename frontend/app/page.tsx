'use client'

import { useEffect } from 'react'
import { motion } from 'framer-motion'
import Link from 'next/link'
import Button from '@/components/Button'

export default function LandingPage() {
  useEffect(() => {
    // Optional: Add analytics or tracking here
  }, [])

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="min-h-screen bg-[#000000] text-white flex flex-col items-center justify-center p-4"
    >
      <header className="mb-8">
        <h1 className="text-4xl font-bold font-sans text-center">BetaBLU</h1>
        <p className="text-center text-lg mt-2">India’s First Advanced AI Research Platform</p>
      </header>

      <main className="w-full max-w-2xl space-y-8">
        <section className="chat-bubble p-6 rounded-3xl shadow-lg">
          <h2 className="text-2xl font-bold mb-4">Welcome to BetaBLU</h2>
          <p className="mb-4">
            BetaBLU empowers developers, researchers, and creators with cutting-edge AI tools. Explore real-time chat, coding environments, research capabilities, AI agent building, content creation, and more—all in one platform.
          </p>
          <div className="flex gap-4">
            <Link href="/auth/login">
              <Button className="w-full">Login</Button>
            </Link>
            <Link href="/auth/signup">
              <Button className="w-full bg-[#1A1A1A] hover:bg-[#2D2D2A]">Sign Up</Button>
            </Link>
          </div>
        </section>

        <section className="chat-bubble p-6 rounded-3xl shadow-lg">
          <h2 className="text-2xl font-bold mb-4">Our Features</h2>
          <ul className="list-disc list-inside space-y-2">
            <li>Real-Time AI Chat with Grok-like Interface</li>
            <li>Codespace Room for Coding and Debugging</li>
            <li>Research Space for Advanced Queries</li>
            <li>AI Agent Builder with LangChain Integration</li>
            <li>Content Creation for Text and Reports</li>
            <li>Premium Subscriptions for Unlimited Access</li>
          </ul>
        </section>
      </main>

      <footer className="mt-8 text-center text-[#A0A0A0]">
        © 2025 BetaBLU. All rights reserved.
      </footer>
    </motion.div>
  )
}