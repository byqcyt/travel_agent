import type { MessageKey } from "@/lib/i18n"

export interface BackgroundPreset {
  id: string
  nameKey: MessageKey
  gradient: string
}

export const BACKGROUND_PRESETS: BackgroundPreset[] = [
  {
    id: "ocean",
    nameKey: "bgOcean",
    gradient: "linear-gradient(135deg, #38bdf8 0%, #3b82f6 50%, #4338ca 100%)",
  },
  {
    id: "sunset",
    nameKey: "bgSunset",
    gradient: "linear-gradient(135deg, #fb923c 0%, #f43f5e 55%, #be185d 100%)",
  },
  {
    id: "forest",
    nameKey: "bgForest",
    gradient: "linear-gradient(135deg, #34d399 0%, #0d9488 50%, #155e75 100%)",
  },
  {
    id: "midnight",
    nameKey: "bgMidnight",
    gradient: "linear-gradient(135deg, #334155 0%, #1e293b 50%, #020617 100%)",
  },
]

export const DEFAULT_BACKGROUND_GRADIENT =
  "linear-gradient(135deg, #60a5fa 0%, #a855f7 50%, #ec4899 100%)"
