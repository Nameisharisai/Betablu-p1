'use client'

import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import Button from '@/components/Button'

export default function ResearchPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<string[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
  }, [status, router])

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!session) return
    try {
      const response = await api.post('/api/v1/research', {
        query,
        user_id: session.user.id,
      })
      setResults(response.data.results || ['No results found'])
      setError('')
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error performing research')
      setResults([])
    }
  }

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4"
    >
      <h1 className="text-2xl font-bold mb-4">Research Space</h1>
      <form onSubmit={handleResearch} className="mb-4">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter your research query..."
          className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none"
        />
        <Button type="submit" className="mt-2 w-full">Search</Button>
      </form>
      {results.length > 0 && (
        <div className="space-y-4">
          {results.map((result, index) => (
            <div key={index} className="chat-bubble p-4">
              {result}
            </div>
          ))}
        </div>
      )}
      {error && (
        <div className="chat-bubble p-4 bg-[#2D2D2A] text-red-500">
          <strong>Error:</strong> {error}
        </div>
      )}
    </motion.div>
  )
}