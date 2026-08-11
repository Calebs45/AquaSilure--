import axios, { AxiosError } from 'axios'
import type { InternalAxiosRequestConfig } from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000,
})

const ACCESS_KEY = 'aquasilure_access'
const REFRESH_KEY = 'aquasilure_refresh'

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY)
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem(ACCESS_KEY, access)
  localStorage.setItem(REFRESH_KEY, refresh)
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getAccessToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let refreshing: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refresh = getRefreshToken()
  if (!refresh) return null
  try {
    const { data } = await axios.post(`${API_BASE}/auth/refresh`, {
      refresh_token: refresh,
    })
    setTokens(data.access_token, data.refresh_token)
    return data.access_token as string
  } catch {
    clearTokens()
    return null
  }
}

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean }
    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true
      refreshing = refreshing ?? refreshAccessToken().finally(() => {
        refreshing = null
      })
      const token = await refreshing
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      }
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export function getErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as {
      detail?: unknown
      errors?: Array<{ loc?: Array<string | number>; msg?: string }>
      code?: string
    } | undefined

    // AquaSilure validation errors carry a user-facing summary plus field details.
    // Prefer the field detail so the form never only says "Erreur de validation".
    if (Array.isArray(data?.errors) && data.errors.length > 0) {
      return data.errors
        .map((item) => {
          const field = item.loc?.filter((part) => part !== 'body').join(' › ')
          const label = field === 'mot_de_passe' ? 'Mot de passe' : field === 'email' ? 'Adresse e-mail' : field
          return label ? `${label} : ${item.msg || 'valeur invalide'}` : item.msg
        })
        .filter(Boolean)
        .join(' · ')
    }
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.detail)) {
      return data.detail
        .map((item: { msg?: string }) => item.msg)
        .filter(Boolean)
        .join(', ')
    }
    return err.message || 'Erreur réseau'
  }
  if (err instanceof Error) return err.message
  return 'Erreur inconnue'
}
