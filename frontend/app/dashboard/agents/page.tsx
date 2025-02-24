'use client'

import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import Button from '@/components/Button'

export default function AgentsPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [agentName, setAgentName] = useState('')
  const [prompt, setPrompt] = useState('You are a helpful AI agent. Respond to: {input}')
  const [model, setModel] = useState('openai')
  const [tools, setTools] = useState<string[]>(['SearchResearch', 'SendSlackNotification', 'CreateNotionPage'])
  const [agents, setAgents] = useState<any[]>([])
  const [error, setError] = useState('')
  const [input, setInput] = useState('')
  const [agentResponse, setAgentResponse] = useState('')

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
    fetchAgents()
  }, [status, router])

  const fetchAgents = async () => {
    if (!session) return
    try {
      const response = await api.get('/api/v1/agents', {
        params: { user_id: session.user.id },
      })
      setAgents(response.data || [])
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error fetching agents')
    }
  }

  const createAgent = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!session) return
    try {
      const response = await api.post('/api/v1/agents', {
        name: agentName,
        user_id: session.user.id,
        prompt,
        model,
        tools,
      })
      setAgents([...agents, response.data.agent])
      setAgentName('')
      setPrompt('You are a helpful AI agent. Respond to: {input}')
      setModel('openai')
      setTools(['SearchResearch', 'SendSlackNotification', 'CreateNotionPage'])
      setError('')
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error creating agent')
    }
  }

  const runAgent = async (agentId: number) => {
    if (!session) return
    try {
      const response = await api.post(`/api/v1/agents/${agentId}/run`, {
        input,
        user_id: session.user.id,
      })
      setAgentResponse(response.data.response)
      setInput('')
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error running agent')
      setAgentResponse('')
    }
  }

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4"
    >
      <h1 className="text-2xl font-bold mb-4">AI Agent Builder</h1>
      <form onSubmit={createAgent} className="mb-4 space-y-4">
        <input
          type="text"
          value={agentName}
          onChange={(e) => setAgentName(e.target.value)}
          placeholder="Enter agent name..."
          className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none"
        />
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Enter agent prompt (e.g., 'You are a helpful AI agent. Respond to: {input}')..."
          className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none h-32"
        />
        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none"
        >
          <option value="openai">OpenAI</option>
          <option value="claude">Claude</option>
          <option value="gemini">Gemini</option>
          <option value="mistral">Mistral</option>
        </select>
        <div className="space-y-2">
          <label className="text-white">Select Tools:</label>
          {['SearchResearch', 'SendSlackNotification', 'CreateNotionPage'].map((tool) => (
            <label key={tool} className="flex items-center space-x-2">
              <input
                type="checkbox"
                checked={tools.includes(tool)}
                onChange={(e) => {
                  if (e.target.checked) setTools([...tools, tool])
                  else setTools(tools.filter(t => t !== tool))
                }}
                className="bg-[#2D2D2A] text-white rounded border-none focus:outline-none"
              />
              <span>{tool}</span>
            </label>
          ))}
        </div>
        <Button type="submit" className="w-full">Create Agent</Button>
      </form>
      {error && (
        <div className="chat-bubble p-4 bg-[#2D2D2A] text-red-500">
          <strong>Error:</strong> {error}
        </div>
      )}
      <div className="mt-4 space-y-4">
        <h2 className="text-xl font-bold">Your Agents</h2>
        {agents.map((agent) => (
          <div key={agent.id} className="chat-bubble p-4">
            <div>{agent.name}</div>
            <div>Model: {agent.config.model}</div>
            <div>Tools: {agent.config.tools.join(', ')}</div>
            <div className="mt-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Test agent input..."
                className="w-full p-2 bg-[#2D2D2A] text-white rounded-3xl border-none focus:outline-none"
              />
              <Button onClick={() => runAgent(agent.id)} className="mt-2 w-full">Run Agent</Button>
              {agentResponse && (
                <div className="mt-2 chat-bubble p-4">
                  <strong>Response:</strong> {agentResponse}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  )
}