'use client'

import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { api, ws } from '@/lib/api'

export default function Chatbox({ userId }: { userId: string }) {
  const { data: session, status } = useSession()
  const [messages, setMessages] = useState<{ text: string; isUser: boolean; id?: number }[]>([])
  const [input, setInput] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (status === 'unauthenticated') return
    const fetchHistory = async () => {
      try {
        const response = await api.get('/api/v1/chat', { params: { user_id: userId } })
        setMessages(response.data.map((m: any) => ({
          text: m.content,
          isUser: m.is_user,
          id: m.id,
        })))
      } catch (err: any) {
        console.error('Error fetching chat history:', err)
      }
    }
    fetchHistory()

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setMessages((prev) => [...prev, { text: data.message, isUser: false }])
      api.post('/api/v1/chat', { user_id: userId, content: data.message, is_user: false })
    }
    return () => ws.close()
  }, [status, userId])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async () => {
    if (!input || !session) return
    const userMessage = { text: input, isUser: true }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    ws.send(JSON.stringify({ message: input, userId: session.user.id }))
    try {
      await api.post('/api/v1/chat', { user_id: userId, content: input, is_user: true })
    } catch (err: any) {
      console.error('Error storing message:', err)
    }
  }

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4"
    >
      <h1 className="text-2xl font-bold mb-4">Chat with BetaBLU</h1>
      <div className="h-80 overflow-y-auto mb-4 space-y-2">
        {messages.map((message, index) => (
          <motion.div
            key={message.id || index}
            initial={{ x: message.isUser ? 50 : -50, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            className={message.isUser ? 'chat-bubble-user' : 'chat-bubble'}
          >
            {message.text}
          </motion.div>
        ))}
        <div ref={messagesEndRef} />
      </div>
      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your message..."
          className="flex-1 p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none"
          onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
        />
        <button
          onClick={sendMessage}
          className="bg-[#1A1A1A] text-white px-4 py-2 rounded-3xl hover:bg-[#2D2D2D] transition"
        >
          Send
        </button>
      </div>
    </motion.div>
  )
}