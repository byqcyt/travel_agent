"use client"

import { createContext, useContext, useEffect, useState, type ReactNode } from "react"

export type AgentType = "team" | "flights" | "hotels"

export interface Message {
  id: string
  content: string
  role: "user" | "assistant"
  timestamp: Date
  agentType: AgentType
}

interface AgentContextType {
  activeAgent: AgentType
  setActiveAgent: (agent: AgentType) => void
  messages: Record<AgentType, Message[]>
  addMessage: (agentType: AgentType, message: Omit<Message, "id" | "timestamp">) => void
  clearMessages: (agentType: AgentType) => void
  isLoading: boolean
  setIsLoading: (loading: boolean) => void
}

const AgentContext = createContext<AgentContextType | undefined>(undefined)

const STORAGE_KEY = "travel-agent-messages"
const AGENTS: AgentType[] = ["team", "flights", "hotels"]

type StoredMessage = Omit<Message, "timestamp"> & { timestamp: string }

function persistMessages(all: Record<AgentType, Message[]>) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all))
  } catch {
    /* quota exceeded: keep working in memory */
  }
}

export function AgentProvider({ children }: { children: ReactNode }) {
  const [activeAgent, setActiveAgent] = useState<AgentType>("team")
  const [messages, setMessages] = useState<Record<AgentType, Message[]>>({
    team: [],
    flights: [],
    hotels: [],
  })
  const [isLoading, setIsLoading] = useState(false)

  // Restore chat history from the last visit (survives page reload).
  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw) as Partial<Record<AgentType, StoredMessage[]>>
      const restored: Record<AgentType, Message[]> = { team: [], flights: [], hotels: [] }
      for (const agent of AGENTS) {
        const list = Array.isArray(parsed?.[agent]) ? parsed[agent]! : []
        restored[agent] = list
          .filter((m) => m && typeof m.content === "string")
          .map((m) => ({
            ...m,
            agentType: m.agentType || agent,
            timestamp: new Date(m.timestamp ?? Date.now()),
          }))
      }
      setMessages(restored)
    } catch {
      /* ignore corrupt storage */
    }
  }, [])

  const addMessage = (agentType: AgentType, message: Omit<Message, "id" | "timestamp">) => {
    const newMessage: Message = {
      ...message,
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      timestamp: new Date(),
      agentType,
    }

    setMessages((prev) => {
      const next = { ...prev, [agentType]: [...prev[agentType], newMessage] }
      persistMessages(next)
      return next
    })
  }

  const clearMessages = (agentType: AgentType) => {
    setMessages((prev) => {
      const next = { ...prev, [agentType]: [] }
      persistMessages(next)
      return next
    })
  }

  return (
    <AgentContext.Provider
      value={{
        activeAgent,
        setActiveAgent,
        messages,
        addMessage,
        clearMessages,
        isLoading,
        setIsLoading,
      }}
    >
      {children}
    </AgentContext.Provider>
  )
}

export function useAgentContext() {
  const context = useContext(AgentContext)
  if (context === undefined) {
    throw new Error("useAgentContext must be used within an AgentProvider")
  }
  return context
}
