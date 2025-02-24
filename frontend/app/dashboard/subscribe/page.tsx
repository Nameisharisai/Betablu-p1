'use client'

import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { useSession } from 'next-auth/react'
import { useRouter } from 'next/navigation'
import { loadStripe } from '@stripe/stripe-js'
import { Elements, useStripe, useElements, CardElement } from '@stripe/react-stripe-js'
import Button from '@/components/Button'

const stripePromise = loadStripe(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY || '')

function CheckoutForm() {
  const stripe = useStripe()
  const elements = useElements()
  const [error, setError] = useState('')
  const { data: session } = useSession()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!stripe || !elements || !session) return

    const cardElement = elements.getElement(CardElement)
    if (!cardElement) return

    try {
      const { error, paymentMethod } = await stripe.createPaymentMethod({
        type: 'card',
        card: cardElement,
      })

      if (error) {
        setError(error.message || 'Payment failed')
        return
      }

      const response = await fetch('/api/v1/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ paymentMethodId: paymentMethod.id, user_id: session.user.id }),
      })

      if (!response.ok) throw new Error('Subscription failed')
      setError('Subscription successful! Redirecting to dashboard...')
      setTimeout(() => window.location.href = '/dashboard', 2000)
    } catch (err: any) {
      setError(err.message || 'Error processing subscription')
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <CardElement className="p-2 bg-[#1A1A1A] text-white rounded-3xl border-none focus:outline-none" />
      {error && <div className="text-red-500">{error}</div>}
      <Button type="submit" disabled={!stripe}>Subscribe</Button>
    </form>
  )
}

export default function SubscribePage() {
  const { status } = useSession()
  const router = useRouter()

  useEffect(() => {
    if (status === 'unauthenticated') {
      router.push('/auth/login')
    }
  }, [status, router])

  if (status === 'loading') return <div className="text-white">Loading...</div>

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="container mx-auto p-4 h-screen flex items-center justify-center"
    >
      <div className="bg-[#2D2D2A] p-6 rounded-3xl shadow-lg w-full max-w-md">
        <h1 className="text-2xl font-bold mb-4 text-white">Upgrade to Premium</h1>
        <p className="mb-4 text-white">Get unlimited chats and coding sessions for $9.99/month.</p>
        <Elements stripe={stripePromise}>
          <CheckoutForm />
        </Elements>
      </div>
    </motion.div>
  )
}