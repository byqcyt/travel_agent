"use client"

import type React from "react"

import { useState, useRef, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card } from "@/components/ui/card"
import { useAgentContext } from "@/contexts/agent-context"
import { useTravelContext } from "@/contexts/travel-context"
import { useLanguage } from "@/contexts/language-context"
import { MessageRenderer } from "@/components/message-renderer"
import { apiService } from "@/services/api-service"
import { Send, Loader2, RotateCcw } from "lucide-react"
import { getThreadId, resetThreadId } from "@/lib/threads"

export function ChatInterface() {
  const [input, setInput] = useState("")
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const { activeAgent, messages, addMessage, clearMessages, isLoading, setIsLoading } = useAgentContext()
  const { preferences } = useTravelContext()
  const { t } = useLanguage()

  const handleNewChat = () => {
    if (isLoading) return
    clearMessages(activeAgent)
    resetThreadId(activeAgent)
  }

  const currentMessages = messages[activeAgent]

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }

  useEffect(() => {
    scrollToBottom()
  }, [currentMessages])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMessage = input.trim()
    setInput("")

    // Add user message
    addMessage(activeAgent, {
      content: userMessage,
      role: "user",
      agentType: activeAgent,
    })

    setIsLoading(true)
    try {
      const response = await apiService.sendMessage({
        message: userMessage,
        agentType: activeAgent,
        travelPreferences: preferences,
        thread_id: getThreadId(activeAgent) || null,
      })

      addMessage(activeAgent, {
        content: response.message,
        role: "assistant",
        agentType: activeAgent,
      })
    } catch (error) {
      console.error("Error sending message:", error)
      addMessage(activeAgent, {
        content: t("errorMessage"),
        role: "assistant",
        agentType: activeAgent,
      })
    } finally {
      setIsLoading(false)
    }
  }

  const getAgentWelcomeMessage = () => {
    const keys = {
      team: "welcomeTeam" as const,
      flights: "welcomeFlights" as const,
      hotels: "welcomeHotels" as const,
    }
    return t(keys[activeAgent])
  }

  return (
    <div className="flex flex-col h-full">
      <div className="bg-white/95 backdrop-blur-sm border-b border-gray-200 p-3 md:p-4">
        <div className="flex items-center justify-between">
          <div className="ml-12 md:ml-0">
            <h2 className="text-lg md:text-xl font-semibold text-gray-900">
              {activeAgent === "team" && t("agentTeam")}
              {activeAgent === "flights" && t("agentFlights")}
              {activeAgent === "hotels" && t("agentHotels")}
            </h2>
            <p className="text-xs md:text-sm text-gray-600 hidden sm:block">
              {activeAgent === "team" && t("agentTeamDesc")}
              {activeAgent === "flights" && t("agentFlightsDesc")}
              {activeAgent === "hotels" && t("agentHotelsDesc")}
            </p>
          </div>
          <div className="flex items-center space-x-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={handleNewChat}
              disabled={isLoading}
              title={t("newChat")}
              className="text-gray-600"
            >
              <RotateCcw className="h-4 w-4 mr-1" />
              <span className="text-xs md:text-sm">{t("newChat")}</span>
            </Button>
            <div className="h-2 w-2 bg-green-500 rounded-full"></div>
            <span className="text-xs md:text-sm text-gray-600">{t("online")}</span>
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {currentMessages.length === 0 && (
          <Card className="bg-white/90 backdrop-blur-sm border-0 shadow-lg">
            <div className="p-4 md:p-6 text-center">
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                {t("welcomePrefix")}{" "}
                {activeAgent === "team"
                  ? t("agentTeam")
                  : activeAgent === "flights"
                    ? t("agentFlights")
                    : t("agentHotels")}
                !
              </h3>
              <p className="text-gray-700 mb-4 text-sm">{getAgentWelcomeMessage()}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm">
                {activeAgent === "team" && (
                  <>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestTeam1q"))}>
                      {t("suggestTeam1")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestTeam2q"))}>
                      {t("suggestTeam2")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestTeam3q"))}>
                      {t("suggestTeam3")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestTeam4q"))}>
                      {t("suggestTeam4")}
                    </Button>
                  </>
                )}
                {activeAgent === "flights" && (
                  <>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestFlight1q"))}>
                      {t("suggestFlight1")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestFlight2q"))}>
                      {t("suggestFlight2")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestFlight3q"))}>
                      {t("suggestFlight3")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestFlight4q"))}>
                      {t("suggestFlight4")}
                    </Button>
                  </>
                )}
                {activeAgent === "hotels" && (
                  <>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestHotel1q"))}>
                      {t("suggestHotel1")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestHotel2q"))}>
                      {t("suggestHotel2")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestHotel3q"))}>
                      {t("suggestHotel3")}
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => setInput(t("suggestHotel4q"))}>
                      {t("suggestHotel4")}
                    </Button>
                  </>
                )}
              </div>
            </div>
          </Card>
        )}

        {currentMessages.map((message) => (
          <MessageRenderer key={message.id} message={message} />
        ))}

        {isLoading && (
          <div className="flex items-center space-x-2 text-gray-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span className="text-sm">{t("thinking")}</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="bg-white/95 backdrop-blur-sm border-t border-gray-200 p-3 md:p-4">
        <form onSubmit={handleSubmit} className="flex space-x-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t("askAnything")}
            className="flex-1 h-12"
            disabled={isLoading}
          />
          <Button type="submit" disabled={!input.trim() || isLoading} className="h-12 px-4">
            <Send className="h-4 w-4" />
          </Button>
        </form>
        <p className="text-xs text-gray-500 mt-2 text-center">
          {t("disclaimer")}
        </p>
      </div>
    </div>
  )
}
