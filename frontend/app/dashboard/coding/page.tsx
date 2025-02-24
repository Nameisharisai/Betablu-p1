'use client'

import { useState, useRef, useEffect } from 'react'
import CodeEditor from '@/components/Editor'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { api } from '@/lib/api'
import Button from '@/components/Button'

export default function CodingPage() {
  const { data: session, status } = useSession()
  const router = useRouter()
  const [code, setCode] = useState('// Write your code here...')
  const [output, setOutput] = useState('')
  const [error, setError] = useState('')
  const [isCanvasOpen, setIsCanvasOpen] = useState(false)
  const editorRef = useRef(null)

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
  }, [status, router])

  const handleEditorDidMount = (editor: any) => {
    editorRef.current = editor
  }

  const runCode = async () => {
    if (!session) return
    try {
      const response = await api.post('/api/v1/coding', {
        code,
        user_id: session.user.id,
      })
      setOutput(response.data.output || 'Code executed successfully!')
      setError('')
    } catch (err: any) {
      setError(err.response?.data?.error || 'Error executing code')
      setOutput('')
    }
  }

  const toggleCanvas = () => {
    setIsCanvasOpen(!isCanvasOpen)
  }

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4"
    >
      <h1 className="text-2xl font-bold mb-4">Codespace Room</h1>
      <div className="flex flex-col gap-4">
        <Button onClick={toggleCanvas} className="w-fit">
          {isCanvasOpen ? 'Close Canvas' : 'Open Canvas for Long Code'}
        </Button>

        {!isCanvasOpen && (
          <CodeEditor
            value={code}
            onChange={setCode}
            height="400px"
            language="javascript"
          />
        )}

        {isCanvasOpen && (
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="fixed inset-0 bg-[#000000] z-50 p-4 overflow-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-bold">Canvas Mode for Long Code</h2>
              <Button onClick={toggleCanvas}>Close</Button>
            </div>
            <CodeEditor
              value={code}
              onChange={setCode}
              height="90vh"
              language="javascript"
              options={{
                minimap: { enabled: true },
                wordWrap: 'on',
                automaticLayout: true,
              }}
            />
          </motion.div>
        )}

        <Button onClick={runCode}>Run Code</Button>
        {output && (
          <div className="chat-bubble p-4">
            <strong>Output:</strong> {output}
          </div>
        )}
        {error && (
          <div className="chat-bubble p-4 bg-[#2D2D2A] text-red-500">
            <strong>Error:</strong> {error}
          </div>
        )}
      </div>
    </motion.div>
  )
}