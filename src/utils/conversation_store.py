"""SQLite-backed storage for chat history and long-term memory.

Keeps conversations across backend restarts (previously an in-memory dict).
One database file lives in <project>/data/travel_agent.db.
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "travel_agent.db"

_lock = threading.Lock()


class ConversationStore:
    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        with _lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent TEXT NOT NULL,
                    thread_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    name TEXT,
                    msg_id TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_thread "
                "ON messages (agent, thread_id, seq)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )

    # ---------- chat history ----------

    def load(self, agent: str, thread_id: str) -> list[AnyMessage]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content, name, msg_id FROM messages "
                "WHERE agent = ? AND thread_id = ? ORDER BY seq",
                (agent, thread_id),
            ).fetchall()

        messages: list[AnyMessage] = []
        for role, content, name, msg_id in rows:
            if role == "human":
                kwargs: dict[str, Any] = {"content": content or ""}
                if msg_id:
                    kwargs["id"] = msg_id
                messages.append(HumanMessage(**kwargs))
            else:
                kwargs = {"content": content or ""}
                if msg_id:
                    kwargs["id"] = msg_id
                if name:
                    kwargs["name"] = name
                messages.append(AIMessage(**kwargs))
        return messages

    def append(self, agent: str, thread_id: str, message: AnyMessage) -> None:
        role = "human" if isinstance(message, HumanMessage) else "ai"
        content = message.content if isinstance(message.content, str) else str(message.content)
        with _lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM messages WHERE agent = ? AND thread_id = ?",
                (agent, thread_id),
            ).fetchone()
            seq = (row[0] if row else 0) + 1
            conn.execute(
                "INSERT INTO messages (agent, thread_id, seq, role, content, name, msg_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    agent,
                    thread_id,
                    seq,
                    role,
                    content or "",
                    getattr(message, "name", None),
                    getattr(message, "id", None),
                ),
            )

    def clear(self, agent: str, thread_id: str) -> None:
        with _lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM messages WHERE agent = ? AND thread_id = ?",
                (agent, thread_id),
            )

    # ---------- long-term memory ----------

    def get_memories(self) -> dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM memories ORDER BY key").fetchall()
        return {k: v for k, v in rows}

    def set_memories(self, items: dict[str, str]) -> None:
        if not items:
            return
        with _lock, self._connect() as conn:
            for key, value in items.items():
                key = str(key).strip()
                value = str(value).strip()
                if not key or not value:
                    continue
                conn.execute(
                    "INSERT INTO memories (key, value, updated_at) "
                    "VALUES (?, ?, datetime('now')) "
                    "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
                    "updated_at = datetime('now')",
                    (key, value),
                )

    def delete_memory(self, key: str) -> None:
        with _lock, self._connect() as conn:
            conn.execute("DELETE FROM memories WHERE key = ?", (key,))

    def clear_memories(self) -> None:
        with _lock, self._connect() as conn:
            conn.execute("DELETE FROM memories")


store = ConversationStore()
