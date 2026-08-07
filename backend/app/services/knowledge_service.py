"""Knowledge base service – CRUD helpers for the knowledge table."""
import json
import logging
from datetime import datetime
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)


async def save_entry(db: aiosqlite.Connection, kind: str,
                     content: dict, tags: list[str], source: str = "user") -> int:
    cursor = await db.execute(
        "INSERT INTO knowledge (kind, content, tags, source, created) "
        "VALUES (?, ?, ?, ?, ?)",
        (kind, json.dumps(content), ",".join(tags), source,
         datetime.utcnow().isoformat()),
    )
    await db.commit()
    return cursor.lastrowid  # type: ignore[return-value]


async def search_entries(db: aiosqlite.Connection, query: str,
                          limit: int = 10) -> list[dict]:
    pattern = f"%{query}%"
    async with db.execute(
        "SELECT id, kind, content, tags, source, created FROM knowledge "
        "WHERE content LIKE ? OR tags LIKE ? ORDER BY created DESC LIMIT ?",
        (pattern, pattern, limit),
    ) as cur:
        rows = await cur.fetchall()
    return [_row_to_dict(r) for r in rows]


async def recent_entries(db: aiosqlite.Connection, limit: int = 20) -> list[dict]:
    async with db.execute(
        "SELECT id, kind, content, tags, source, created FROM knowledge "
        "ORDER BY created DESC LIMIT ?",
        (limit,),
    ) as cur:
        rows = await cur.fetchall()
    return [_row_to_dict(r) for r in rows]


def _row_to_dict(row) -> dict:
    return {
        "id": row["id"],
        "kind": row["kind"],
        "content": json.loads(row["content"]),
        "tags": row["tags"],
        "source": row["source"],
        "created": row["created"],
    }
