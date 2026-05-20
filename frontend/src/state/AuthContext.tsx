import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { apiFetch, AuthUser, clearToken, getToken, setToken } from '../services/api'

export type AuthState = {
  user: AuthUser | null
  token: string | null
  loading: boolean
  login: (token: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthState | undefined>(undefined)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [token, setTokenState] = useState<string | null>(getToken())
  const [loading, setLoading] = useState<boolean>(true)

  const fetchUser = useCallback(async () => {
    try {
      const data = await apiFetch<AuthUser>('/auth/me')
      setUser(data)
    } catch {
      setUser(null)
      clearToken()
      setTokenState(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (token) {
      fetchUser()
    } else {
      setLoading(false)
    }
  }, [token, fetchUser])

  const login = useCallback(async (newToken: string) => {
    setToken(newToken)
    setTokenState(newToken)
    await fetchUser()
  }, [fetchUser])

  const logout = useCallback(() => {
    clearToken()
    setTokenState(null)
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, token, loading, login, logout }),
    [user, token, loading, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}
