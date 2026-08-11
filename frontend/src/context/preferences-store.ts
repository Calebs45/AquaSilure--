import { createContext } from 'react'

export type ThemeMode = 'dark' | 'light'
export type UnitSystem = 'METRIC' | 'IMPERIAL'

export interface WorkspacePreferences {
  theme: ThemeMode
  language: 'fr' | 'en'
  timezone: string
  units: UnitSystem
  notifyCritical: boolean
  notifyMaintenance: boolean
  compactTables: boolean
}

export interface PreferencesContextValue {
  preferences: WorkspacePreferences
  updatePreferences: (patch: Partial<WorkspacePreferences>) => void
  resetPreferences: () => void
}

export const DEFAULT_PREFERENCES: WorkspacePreferences = {
  theme: 'dark',
  language: 'fr',
  timezone: 'Africa/Douala',
  units: 'METRIC',
  notifyCritical: true,
  notifyMaintenance: true,
  compactTables: false,
}

export const PreferencesContext = createContext<PreferencesContextValue | undefined>(undefined)
