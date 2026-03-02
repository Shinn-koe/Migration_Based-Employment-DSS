import React, { createContext, useContext, useEffect, useMemo, useState } from 'react'
import type { ProfileOut, RunOut } from '@/api/types'

type AppState = {
  profile: ProfileOut | null
  run: RunOut | null
  setProfile: (p: ProfileOut | null) => void
  setRun: (r: RunOut | null) => void
  clearAll: () => void
}

const Ctx = createContext<AppState | null>(null)

const LS_PROFILE = 'migdss_profile'
const LS_RUN = 'migdss_run'

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const [profile, setProfileState] = useState<ProfileOut | null>(null)
  const [run, setRunState] = useState<RunOut | null>(null)

  useEffect(() => {
    try {
      const p = localStorage.getItem(LS_PROFILE)
      const r = localStorage.getItem(LS_RUN)
      if (p) setProfileState(JSON.parse(p))
      if (r) setRunState(JSON.parse(r))
    } catch {
      // ignore
    }
  }, [])

  const setProfile = (p: ProfileOut | null) => {
    setProfileState(p)
    if (p) localStorage.setItem(LS_PROFILE, JSON.stringify(p))
    else localStorage.removeItem(LS_PROFILE)
  }

  const setRun = (r: RunOut | null) => {
    setRunState(r)
    if (r) localStorage.setItem(LS_RUN, JSON.stringify(r))
    else localStorage.removeItem(LS_RUN)
  }

  const clearAll = () => {
    setProfile(null)
    setRun(null)
  }

  const value = useMemo(() => ({ profile, run, setProfile, setRun, clearAll }), [profile, run])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export function useAppState() {
  const v = useContext(Ctx)
  if (!v) throw new Error('useAppState must be used within AppStateProvider')
  return v
}
