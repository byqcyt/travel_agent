import { v4 as uuidv4 } from "uuid"

export type ThreadAgent = "team" | "flights" | "hotels"

const KEY_PREFIX = "travel-agent-thread-"

export function threadStorageKey(agent: ThreadAgent): string {
  return `${KEY_PREFIX}${agent}`
}

/**
 * Each agent keeps its own thread_id so conversations never mix.
 * Stored per-agent in localStorage; created on first use.
 */
export function getThreadId(agent: ThreadAgent): string {
  if (typeof window === "undefined") return ""
  const key = threadStorageKey(agent)
  try {
    let id = localStorage.getItem(key)
    if (!id) {
      id = uuidv4()
      localStorage.setItem(key, id)
    }
    return id
  } catch {
    return ""
  }
}

/** Start a fresh conversation for the given agent. */
export function resetThreadId(agent: ThreadAgent): string {
  const id = uuidv4()
  try {
    localStorage.setItem(threadStorageKey(agent), id)
  } catch {
    /* ignore storage errors */
  }
  return id
}
