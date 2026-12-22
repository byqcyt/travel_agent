"use client"

import { useEffect, useRef, useState, type ChangeEvent } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Brain, CalendarDays, Palette, Upload } from "lucide-react"
import { useTravelContext } from "@/contexts/travel-context"
import { useLanguage } from "@/contexts/language-context"
import { useBackground } from "@/contexts/background-context"
import { BACKGROUND_PRESETS, DEFAULT_BACKGROUND_GRADIENT } from "@/lib/backgrounds"
import { apiService } from "@/services/api-service"

export function TravelSettings() {
  const { preferences, updatePreferences, resetPreferences } = useTravelContext()
  const { lang, setLang, t } = useLanguage()
  const { background, setBackground, resetBackground } = useBackground()
  const [localPreferences, setLocalPreferences] = useState(preferences)
  const [imageUrl, setImageUrl] = useState("")
  const [bgError, setBgError] = useState("")
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [memories, setMemories] = useState<Record<string, string>>({})
  const [memoryLoading, setMemoryLoading] = useState(false)

  const loadMemories = async () => {
    setMemoryLoading(true)
    const data = await apiService.getMemories()
    setMemories(data)
    setMemoryLoading(false)
  }

  const handleClearMemories = async () => {
    await apiService.clearMemories()
    setMemories({})
  }

  useEffect(() => {
    void loadMemories()
  }, [])

  const activePreset = background.type === "preset" ? background.preset : null
  const isDefaultBg = background.type === "default"

  const handleFile = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    e.target.value = ""
    if (!file) return
    if (!file.type.startsWith("image/")) {
      setBgError(t("bgInvalidFile"))
      return
    }
    try {
      const dataUrl = await compressImage(file)
      const ok = setBackground({ type: "image", url: dataUrl })
      setBgError(ok ? "" : t("bgSaveFailed"))
      if (ok) setImageUrl("")
    } catch {
      setBgError(t("bgInvalidFile"))
    }
  }

  const applyImageUrl = () => {
    const url = imageUrl.trim()
    if (!url) return
    const ok = setBackground({ type: "image", url })
    setBgError(ok ? "" : t("bgSaveFailed"))
    if (ok) setImageUrl("")
  }

  const handleSave = () => {
    updatePreferences(localPreferences)
  }

  const handleReset = () => {
    resetPreferences()
    setLocalPreferences({
      departureDate: "",
      endDate: "",
      destination: "",
      numGuests: 2,
    })
  }

  const updateLocalPreferences = (updates: Partial<typeof localPreferences>) => {
    setLocalPreferences((prev) => ({ ...prev, ...updates }))
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="text-center mb-8">
          <h1 className="text-2xl md:text-3xl font-bold text-white mb-2">{t("settingsTitle")}</h1>
          <p className="text-white/80">{t("settingsDesc")}</p>
        </div>

        {/* Language Card */}
        <Card className="bg-white/95 backdrop-blur-sm border-0 shadow-xl">
          <CardContent className="p-5">
            <div className="flex items-center justify-between gap-4">
              <div>
                <h3 className="font-semibold text-base">{t("language")}</h3>
                <p className="text-sm text-gray-600">{t("languageDesc")}</p>
              </div>
              <div className="flex rounded-lg border border-gray-300 overflow-hidden shrink-0">
                <button
                  type="button"
                  onClick={() => setLang("en")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    lang === "en" ? "bg-blue-500 text-white" : "bg-white text-gray-700 hover:bg-gray-100"
                  }`}
                >
                  {t("english")}
                </button>
                <button
                  type="button"
                  onClick={() => setLang("zh")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    lang === "zh" ? "bg-blue-500 text-white" : "bg-white text-gray-700 hover:bg-gray-100"
                  }`}
                >
                  {t("chinese")}
                </button>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Background Card */}
        <Card className="bg-white/95 backdrop-blur-sm border-0 shadow-xl">
          <CardContent className="p-5 space-y-4">
            <div>
              <h3 className="font-semibold text-base flex items-center gap-2">
                <Palette className="h-4 w-4 text-blue-500" />
                {t("background")}
              </h3>
              <p className="text-sm text-gray-600">{t("backgroundDesc")}</p>
            </div>

            {/* Presets */}
            <div className="grid grid-cols-3 sm:grid-cols-5 gap-2">
              <button
                type="button"
                onClick={() => setBackground({ type: "default" })}
                className={`rounded-lg border-2 p-1 transition ${
                  isDefaultBg ? "border-blue-500" : "border-transparent hover:border-gray-300"
                }`}
              >
                <span
                  className="block h-12 rounded-md"
                  style={{ backgroundImage: DEFAULT_BACKGROUND_GRADIENT }}
                />
                <span className="mt-1 block text-xs text-gray-700">{t("bgDefault")}</span>
              </button>
              {BACKGROUND_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => setBackground({ type: "preset", preset: preset.id })}
                  className={`rounded-lg border-2 p-1 transition ${
                    activePreset === preset.id
                      ? "border-blue-500"
                      : "border-transparent hover:border-gray-300"
                  }`}
                >
                  <span
                    className="block h-12 rounded-md"
                    style={{ backgroundImage: preset.gradient }}
                  />
                  <span className="mt-1 block text-xs text-gray-700">{t(preset.nameKey)}</span>
                </button>
              ))}
            </div>

            {/* Upload local image or use an image URL */}
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleFile}
              />
              <Button
                type="button"
                variant="outline"
                onClick={() => fileInputRef.current?.click()}
                className="shrink-0"
              >
                <Upload className="h-4 w-4 mr-1.5" />
                {t("uploadImage")}
              </Button>
              <div className="flex flex-1 gap-2">
                <Input
                  value={imageUrl}
                  onChange={(e) => setImageUrl(e.target.value)}
                  placeholder={t("imageUrlPlaceholder")}
                  className="h-10"
                />
                <Button type="button" onClick={applyImageUrl} disabled={!imageUrl.trim()}>
                  {t("apply")}
                </Button>
              </div>
            </div>

            {bgError && <p className="text-sm text-red-600">{bgError}</p>}

            <div className="flex justify-end">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => {
                  resetBackground()
                  setImageUrl("")
                  setBgError("")
                }}
              >
                {t("restoreDefault")}
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* AI Memory Card */}
        <Card className="bg-white/95 backdrop-blur-sm border-0 shadow-xl">
          <CardContent className="p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="font-semibold text-base flex items-center gap-2">
                  <Brain className="h-4 w-4 text-blue-500" />
                  {t("memory")}
                </h3>
                <p className="text-sm text-gray-600">{t("memoryDesc")}</p>
              </div>
              <div className="flex gap-1 shrink-0">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => void loadMemories()}
                  disabled={memoryLoading}
                >
                  {t("refresh")}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="text-red-600 hover:text-red-700"
                  onClick={() => void handleClearMemories()}
                  disabled={Object.keys(memories).length === 0}
                >
                  {t("clearMemory")}
                </Button>
              </div>
            </div>
            {Object.keys(memories).length === 0 ? (
              <p className="text-sm text-gray-500">{t("memoryEmpty")}</p>
            ) : (
              <ul className="space-y-1 text-sm">
                {Object.entries(memories).map(([key, value]) => (
                  <li key={key} className="flex items-start gap-2">
                    <span className="shrink-0 rounded bg-blue-50 px-1.5 py-0.5 text-xs text-blue-700">{key}</span>
                    <span className="text-gray-700">{value}</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Main Settings Card */}
        <Card className="bg-white/95 backdrop-blur-sm border-0 shadow-xl">
          <CardHeader className="text-center pb-4">
            <CardTitle className="flex items-center justify-center gap-2 text-xl">
              <CalendarDays className="h-5 w-5 text-blue-500" />
              {t("tripDetails")}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Destination */}
            <div>
              <Label htmlFor="destination" className="text-base font-medium">
                {t("whereGoing")}
              </Label>
              <Input
                id="destination"
                placeholder={t("destinationPlaceholder")}
                value={localPreferences.destination}
                onChange={(e) => updateLocalPreferences({ destination: e.target.value })}
                className="mt-2 text-base h-12"
              />
            </div>

            {/* Dates */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="departureDate" className="text-base font-medium">
                  {t("departureDate")}
                </Label>
                <Input
                  id="departureDate"
                  type="date"
                  value={localPreferences.departureDate}
                  onChange={(e) => updateLocalPreferences({ departureDate: e.target.value })}
                  className="mt-2 text-base h-12"
                />
              </div>
              <div>
                <Label htmlFor="endDate" className="text-base font-medium">
                  {t("returnDate")}
                </Label>
                <Input
                  id="endDate"
                  type="date"
                  value={localPreferences.endDate}
                  onChange={(e) => updateLocalPreferences({ endDate: e.target.value })}
                  className="mt-2 text-base h-12"
                />
              </div>
            </div>

            {/* Number of Guests */}
            <div>
              <Label htmlFor="numGuests" className="text-base font-medium">
                {t("numGuests")}
              </Label>
              <div className="flex items-center mt-2 space-x-4">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => updateLocalPreferences({ numGuests: Math.max(1, localPreferences.numGuests - 1) })}
                  className="h-12 w-12"
                >
                  -
                </Button>
                <div className="flex-1 text-center">
                  <div className="text-2xl font-bold">{localPreferences.numGuests}</div>
                  <div className="text-sm text-gray-600">{t("guests")}</div>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => updateLocalPreferences({ numGuests: Math.min(20, localPreferences.numGuests + 1) })}
                  className="h-12 w-12"
                >
                  +
                </Button>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-col sm:flex-row gap-3 pt-4">
              <Button variant="outline" onClick={handleReset} className="flex-1 h-12 bg-transparent">
                {t("reset")}
              </Button>
              <Button onClick={handleSave} className="flex-1 h-12 bg-blue-500 hover:bg-blue-600">
                {t("saveSettings")}
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card className="bg-white/90 backdrop-blur-sm border-0">
          <CardContent className="p-4">
            <h3 className="font-semibold mb-3 text-center">{t("quickActions")}</h3>
            <div className="grid grid-cols-2 gap-2">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => updateLocalPreferences({ destination: "Paris, France" })}
                className="text-xs"
              >
                🇫🇷 {t("cityParis")}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => updateLocalPreferences({ destination: "Tokyo, Japan" })}
                className="text-xs"
              >
                🇯🇵 {t("cityTokyo")}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => updateLocalPreferences({ destination: "New York, USA" })}
                className="text-xs"
              >
                🇺🇸 {t("cityNewYork")}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => updateLocalPreferences({ destination: "London, UK" })}
                className="text-xs"
              >
                🇬🇧 {t("cityLondon")}
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

/** Read an uploaded image, scale it down and re-encode as JPEG so it fits in localStorage. */
function compressImage(file: File, maxWidth = 1920, quality = 0.85): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error("read failed"))
    reader.onload = () => {
      const img = new window.Image()
      img.onerror = () => reject(new Error("invalid image"))
      img.onload = () => {
        const scale = Math.min(1, maxWidth / img.width)
        const canvas = document.createElement("canvas")
        canvas.width = Math.round(img.width * scale)
        canvas.height = Math.round(img.height * scale)
        const ctx = canvas.getContext("2d")
        if (!ctx) {
          reject(new Error("no canvas context"))
          return
        }
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
        resolve(canvas.toDataURL("image/jpeg", quality))
      }
      img.src = String(reader.result)
    }
    reader.readAsDataURL(file)
  })
}
