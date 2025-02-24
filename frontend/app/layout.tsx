import '../styles/globals.css'
import { ReactNode } from 'react'
import { SessionProvider } from 'next-auth/react'
import Sidebar from '@/components/Sidebar'

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="bg-[#000000] text-white">
      <body className="font-sans antialiased flex">
        <SessionProvider>
          <Sidebar />
          <main className="ml-64 w-full">{children}</main>
        </SessionProvider>
      </body>
    </html>
  )
}