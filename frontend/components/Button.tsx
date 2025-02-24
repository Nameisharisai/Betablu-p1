'use client'

import { ReactNode, ButtonHTMLAttributes } from 'react'
import { motion } from 'framer-motion'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  className?: string
  onClick?: () => void
  children: ReactNode
  disabled?: boolean
  type?: 'button' | 'submit'
}

export default function Button({ 
  children, 
  className = '', 
  onClick = () => {}, 
  ...props 
}: ButtonProps) {
  return (
    <motion.button
      whileHover={{ scale: 1.05 }}
      whileTap={{ scale: 0.95 }}
      onClick={onClick}
      className={`bg-[#1A1A1A] text-white px-4 py-2 rounded-3xl hover:bg-[#2D2D2D] transition ${className} ${props.disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
      {...props}
    >
      {children}
    </motion.button>
  )
}