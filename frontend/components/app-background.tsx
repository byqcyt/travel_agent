"use client"

import { useBackground } from "@/contexts/background-context"
import { BACKGROUND_PRESETS } from "@/lib/backgrounds"

export function AppBackground() {
  const { background } = useBackground()

  if (background.type === "image" && background.url) {
    return (
      <>
        <div
          className="absolute inset-0 bg-cover bg-center"
          style={{ backgroundImage: `url(${JSON.stringify(background.url)})` }}
        />
        <div className="absolute inset-0 bg-black/25" />
      </>
    )
  }

  if (background.type === "preset") {
    const preset = BACKGROUND_PRESETS.find((p) => p.id === background.preset)
    if (preset) {
      return <div className="absolute inset-0" style={{ backgroundImage: preset.gradient }} />
    }
  }

  return (
    <>
      <div className="absolute inset-0 bg-gradient-to-br from-blue-400 via-purple-500 to-pink-500" />
      <div className="absolute inset-0 bg-[url('/mountain-ocean-landscape.png')] bg-cover bg-center opacity-20" />
      <div className="absolute inset-0 bg-gradient-to-br from-blue-600/30 via-purple-600/30 to-pink-600/30" />
    </>
  )
}
