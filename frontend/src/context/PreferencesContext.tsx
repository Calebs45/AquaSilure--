import { useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { DEFAULT_PREFERENCES, PreferencesContext } from './preferences-store'
import type { WorkspacePreferences } from './preferences-store'

const STORAGE_KEY = 'aquasilure_workspace_preferences_v1'

function readPreferences(): WorkspacePreferences {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? { ...DEFAULT_PREFERENCES, ...JSON.parse(raw) } : DEFAULT_PREFERENCES
  } catch {
    return DEFAULT_PREFERENCES
  }
}

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState<WorkspacePreferences>(readPreferences)

  useEffect(() => {
    document.documentElement.dataset.theme = preferences.theme
    document.documentElement.dataset.density = preferences.compactTables ? 'compact' : 'comfortable'
    localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences))
  }, [preferences])

  const value = useMemo(() => ({
    preferences,
    updatePreferences: (patch: Partial<WorkspacePreferences>) => setPreferences((current) => ({ ...current, ...patch })),
    resetPreferences: () => setPreferences(DEFAULT_PREFERENCES),
  }), [preferences])

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>
}
