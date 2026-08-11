import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { authApi } from '../api/services'
import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  setTokens,
} from '../api/client'
import type { User } from '../types/api'
import { AuthContext } from './auth-store'
import type { AuthContextValue } from './auth-store'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    const token = getAccessToken()
    if (!token) {
      setUser(null)
      return
    }
    const me = await authApi.me()
    setUser(me)
  }, [])

  useEffect(() => {
    ;(async () => {
      try {
        if (getAccessToken()) {
          await refreshUser()
        }
      } catch {
        clearTokens()
        setUser(null)
      } finally {
        setLoading(false)
      }
    })()
  }, [refreshUser])

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await authApi.login(email, password)
    setTokens(tokens.access_token, tokens.refresh_token)
    const me = await authApi.me()
    setUser(me)
  }, [])

  const register = useCallback(
    async (payload: {
      prenom: string
      nom: string
      email: string
      mot_de_passe: string
    }) => {
      await authApi.register(payload)
      await login(payload.email, payload.mot_de_passe)
    },
    [login],
  )

  const logout = useCallback(async () => {
    try {
      await authApi.logout(getRefreshToken() || undefined)
    } catch {
      // ignore
    } finally {
      clearTokens()
      setUser(null)
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      isAuthenticated: !!user,
      isTechnicien: user?.role_plateforme === 'TECHNICIEN_AQUASILURE',
      login,
      register,
      logout,
      refreshUser,
    }),
    [user, loading, login, register, logout, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
