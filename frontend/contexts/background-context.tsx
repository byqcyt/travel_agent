"use client"

import { createContext, useContext, useEffect, useState, type ReactNode } from "react"

export type BackgroundSetting =
  | { type: "default" }
  | { type: "preset"; preset: string }
  | { type: "image"; url: string }

interface BackgroundContextValue {
  background: BackgroundSetting
  /** Persists and applies the background. Returns false if it could not be saved locally. */
  setBackground: (bg: BackgroundSetting) => boolean
  resetBackground: () => void
}

const BackgroundContext = createContext<BackgroundContextValue | undefined>(undefined)

const STORAGE_KEY = "travel-agent-bg"

export function BackgroundProvider({ children }: { children: ReactNode }) {
  const [background, setBackgroundState] = useState<BackgroundSetting>({ type: "default" })

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw) as BackgroundSetting
      if (
        parsed &&
        typeof parsed === "object" &&
        (parsed.type === "default" ||
          (parsed.type === "preset" && typeof parsed.preset === "string") ||
          (parsed.type === "image" && typeof parsed.url === "string" && parsed.url.length > 0))
      ) {
        setBackgroundState(parsed)
      }
    } catch {
      /* ignore corrupt stored value */
    }
  }, [])

  const setBackground = (bg: BackgroundSetting): boolean => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(bg))
      setBackgroundState(bg)
      return true
    } catch {
      // Likely quota exceeded for a large data URL
      setBackgroundState(bg)
      return false
    }
  }

  const resetBackground = () => {
    try {
      localStorage.removeItem(STORAGE_KEY)
    } catch {
      /* ignore */
    }
    setBackgroundState({ type: "default" })
  }

  return (
    <BackgroundContext.Provider value={{ background, setBackground, resetBackground }}>
      {children}
    </BackgroundContext.Provider>
  )
}

export function useBackground() {
  const ctx = useContext(BackgroundContext)
  if (!ctx) throw new Error("useBackground must be used within BackgroundProvider")
  return ctx
}
