import { NextApiRequest, NextApiResponse } from 'next'
import axios, { AxiosInstance } from 'axios'

const api: AxiosInstance = axios.create({
  baseURL: process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

export const ws = new WebSocket(
  `${process.env.NEXT_PUBLIC_BACKEND_URL?.replace('http', 'ws')}/ws/chat`
)

export default api