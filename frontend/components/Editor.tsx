'use client'

import Editor from '@monaco-editor/react'
import { useRef } from 'react'

interface EditorProps {
  value: string
  onChange: (value: string | undefined) => void
  height: string
  language?: string
  options?: any
}

export default function CodeEditor({ value, onChange, height, language = 'javascript', options = {} }: EditorProps) {
  const editorRef = useRef(null)

  const handleEditorDidMount = (editor: any) => {
    editorRef.current = editor
  }

  return (
    <Editor
      height={height}
      defaultLanguage={language}
      value={value}
      onChange={onChange}
      onMount={handleEditorDidMount}
      theme="vs-dark"
      className="rounded-3xl shadow-lg"
      options={{
        minimap: { enabled: false },
        fontSize: 14,
        lineNumbers: 'on',
        scrollBeyondLastLine: false,
        ...options,
      }}
    />
  )
}