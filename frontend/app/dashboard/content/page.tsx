'use client'

import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import Button from '@/components/Button'

export default function ContentPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [prompt, setPrompt] = useState('')
  const [content, setContent] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
  }, [status, router])

  const generateContent = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!session) return
    try {
      const response = await api.post('/api/v1/content', {
        prompt,
        user_id: session.user.id,
      })
      setContent(response.data.content || 'No content generated')
      setError('')
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error generating content')
      setContent('')
    }
  }

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4"
    >
      <h1 className="text-2xl font-bold mb-4">Content Creation</h1>
      <form onSubmit={generateContent} className="mb-4">
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Enter your content prompt..."
          className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none h-32"
        />
        <Button type="submit" className="mt-2 w-full">Generate Content</Button>
      </form>
      {content && (
        <div className="chat-bubble p-4">
          <strong>Generated Content:</strong> {content}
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