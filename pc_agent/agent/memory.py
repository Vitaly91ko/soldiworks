"""
Local memory / knowledge-base store backed by SQLite.
Saves every teaching session, task result, and user feedback so the agent
can include relevant context in future LLM calls.
"""
import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)

_DB_PATH = os.getenv("AGENT_DB_PATH", "agent_memory.db")


class MemoryStore:
    def __init__(self) -> None:
        self._db: aiosqlite.Connection | None = None

    async def init(self) -> None:
        self._db = await aiosqlite.connect(_DB_PATH)
        await self._db.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                kind      TEXT NOT NULL,          -- 'lesson' | 'task' | 'feedback'
                content   TEXT NOT NULL,           -- JSON blob
                tags      TEXT DEFAULT '',
                created   TEXT NOT NULL
            )
        """)
        await self._db.commit()
        log.info("Memory store initialised at %s", _DB_PATH)

    async def save(self, kind: str, content: dict, tags: list[str] | None = None) -> int:
        assert self._db is not None, "Call init() first"
        tags_str = ",".join(tags or [])
        created = datetime.utcnow().isoformat()
        cursor = await self._db.execute(
            "INSERT INTO memories (kind, content, tags, created) VALUES (?, ?, ?, ?)",
            (kind, json.dumps(content), tags_str, created),
        )
        await self._db.commit()
        row_id = cursor.lastrowid
        log.debug("Saved memory id=%d kind=%s", row_id, kind)
        return row_id  # type: ignore[return-value]

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """Very simple full-text search via LIKE – good enough for MVP."""
        assert self._db is not None
        pattern = f"%{query}%"
        async with self._db.execute(
            "SELECT id, kind, content, tags, created FROM memories "
            "WHERE content LIKE ? ORDER BY created DESC LIMIT ?",
            (pattern, limit),
        ) as cur:
            rows = await cur.fetchall()
        return [
            {"id": r[0], "kind": r[1], "content": json.loads(r[2]),
             "tags": r[3], "created": r[4]}
            for r in rows
        ]

    async def recent(self, limit: int = 20) -> list[dict]:
        assert self._db is not None
        async with self._db.execute(
            "SELECT id, kind, content, tags, created FROM memories "
            "ORDER BY created DESC LIMIT ?",
            (limit,),
        ) as cur:
            rows = await cur.fetchall()
        return [
            {"id": r[0], "kind": r[1], "content": json.loads(r[2]),
             "tags": r[3], "created": r[4]}
            for r in rows
        ]

    async def close(self) -> None:
        if self._db:
            await self._db.close()
