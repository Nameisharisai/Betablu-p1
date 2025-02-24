'use client'

import { useState } from 'react'
import { motion } from 'framer-motion'
import { signIn } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import Button from '@/components/Button'

export default function SignupPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const router = useRouter()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const result = await signIn('credentials', {
      email,
      password,
      redirect: false,
      action: 'signup',
    })
    if (result?.error) {
      setError(result.error)
    } else {
      router.push('/dashboard')
    }
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4 h-screen flex items-center justify-center"
    >
      <div className="bg-[#2D2D2A] p-6 rounded-3xl shadow-lg w-full max-w-md">
        <h1 className="text-2xl font-bold mb-4 text-white">Sign Up for BetaBLU</h1>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="w-full p-2 bg-[#1A1A1A] text-white rounded-3xl border-none focus:outline-none"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            className="w-full p-2 bg-[#1A1A1A] text-white rounded-3xl border-none focus:outline-none"
          />
          {error && <div className="text-red-500">{error}</div>}
          <Button type="submit" className="w-full" onClick={() => {}}>Sign Up</Button>
        </form>
        <p className="mt-4 text-white">
          Already have an account?{' '}
          <a href="/auth/login" className="text-blue-400 hover:underline">
            Login
          </a>
        </p>
      </div>
    </motion.div>
  )
}