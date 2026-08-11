import { createContext } from 'react'
import type { User } from '../types/api'

export interface AuthContextValue {
  user: User | null
  loading: boolean
  isAuthenticated: boolean
  isTechnicien: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: { prenom: string; nom: string; email: string; mot_de_passe: string }) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined)
