"""Long-term memory: extract durable user facts with an LLM and inject them into prompts."""

from __future__ import annotations

import os
import threading

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from src.utils.conversation_store import store
from src.utils.help import ChatDeepSeek

MEMORY_SYSTEM_PROMPT = """You maintain long-term memory about a single user of a travel assistant.

From the user's latest message, extract only durable facts worth remembering across future sessions:
- name / nickname
- home city / departure city
- travel preferences (airlines, cabin, hotel style, budget level, dietary needs)
- travel companions / family facts
- language preference
Ignore one-off trip details (specific dates, destinations of the current trip), questions, and anything the user did not state.
Do not guess. Values must be short (one sentence max). Return an empty list when nothing is worth remembering.
You may update existing keys when the new message contradicts them."""


class MemoryItem(BaseModel):
    key: str = Field(description="short snake_case identifier, e.g. 'name', 'home_city', 'airline_preference'")
    value: str = Field(description="short fact about the user")


class MemoryUpdate(BaseModel):
    memories: list[MemoryItem] = Field(
        default_factory=list,
        description="new or updated memories; empty list if nothing durable was stated",
    )


_memory_llm = None


def _get_memory_llm():
    global _memory_llm
    if _memory_llm is None:
        model_id = os.environ.get("HOTEL_AGENT_MODEL_ID") or "deepseek-chat"
        _memory_llm = ChatDeepSeek(model=model_id, temperature=0)
    return _memory_llm


def memory_note() -> str:
    """System-context note with stored user memories ('' when empty)."""
    memories = store.get_memories()
    if not memories:
        return ""
    lines = "\n".join(f"- {k}: {v}" for k, v in memories.items())
    return (
        "Long-term memory about this user from previous sessions "
        "(use it naturally when relevant; do not recite the list):\n" + lines
    )


def remember_from_query(query: str) -> None:
    """Extract durable facts from one user message and merge them into the store."""
    if not query or len(query.strip()) < 4:
        return
    try:
        existing = store.get_memories()
        llm = _get_memory_llm().with_structured_output(MemoryUpdate, method="function_calling")
        result = llm.invoke(
            [
                SystemMessage(content=MEMORY_SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"Existing memories: {existing if existing else '(none)'}\n\n"
                        f"User's latest message:\n{query}"
                    )
                ),
            ]
        )
        items = result.memories if result else []
        updates = {item.key: item.value for item in items if item.key and item.value}
        if updates:
            store.set_memories(updates)
            print(f"memory: saved {list(updates)}")
    except Exception as exc:  # never let memory extraction break a chat request
        print(f"memory: extraction skipped ({type(exc).__name__}: {exc})")


def remember_async(query: str) -> None:
    """Fire-and-forget memory extraction in a daemon thread."""
    try:
        threading.Thread(target=remember_from_query, args=(query,), daemon=True).start()
    except Exception:
        pass
