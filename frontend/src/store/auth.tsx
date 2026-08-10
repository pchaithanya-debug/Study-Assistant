import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { api } from '../lib/api'

export interface User {
  id: number
  email: string
  full_name: string
  is_onboarded: boolean
  xp: number
  streak: number
  created_at: string
}

interface AuthCtx {
  user: User | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, full_name: string) => Promise<void>
  logout: () => void
  setUser: (u: User | null) => void
}

const Ctx = createContext<AuthCtx>(null as unknown as AuthCtx)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(localStorage.getItem('sc_token'))
  const [loading, setLoading] = useState<boolean>(true)

  useEffect(() => {
    const t = localStorage.getItem('sc_token')
    if (!t) {
      setLoading(false)
      return
    }
    api
      .get('/auth/me')
      .then((r) => setUser(r.data))
      .catch(() => localStorage.removeItem('sc_token'))
      .finally(() => setLoading(false))
  }, [])

  const login = async (email: string, password: string) => {
    const r = await api.post('/auth/login', { email, password })
    localStorage.setItem('sc_token', r.data.access_token)
    setToken(r.data.access_token)
    const me = await api.get('/auth/me')
    setUser(me.data)
  }

  const register = async (email: string, password: string, full_name: string) => {
    const r = await api.post('/auth/register', { email, password, full_name })
    localStorage.setItem('sc_token', r.data.access_token)
    setToken(r.data.access_token)
    const me = await api.get('/auth/me')
    setUser(me.data)
  }

  const logout = () => {
    localStorage.removeItem('sc_token')
    localStorage.removeItem('sc_user')
    setToken(null)
    setUser(null)
  }

  return (
    <Ctx.Provider value={{ user, token, loading, login, register, logout, setUser }}>
      {children}
    </Ctx.Provider>
  )
}

export const useAuth = () => useContext(Ctx)
