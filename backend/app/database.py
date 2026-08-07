"""
Database initialisation and shared async connection.
"""
import aiosqlite
import logging
import os

log = logging.getLogger(__name__)

_DB_PATH = os.getenv("DB_PATH", "soldiworks.db")
_db: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global _db
    if _db is None:
        _db = await aiosqlite.connect(_DB_PATH)
        _db.row_factory = aiosqlite.Row
    return _db


async def init_db() -> None:
    db = await get_db()
    await db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL,
            created  TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS messages (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            role      TEXT NOT NULL,   -- 'user' | 'assistant' | 'agent'
            content   TEXT NOT NULL,
            session   TEXT NOT NULL DEFAULT 'default',
            created   TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id   TEXT UNIQUE NOT NULL,
            action    TEXT NOT NULL,
            params    TEXT NOT NULL DEFAULT '{}',
            status    TEXT NOT NULL DEFAULT 'pending',
            result    TEXT,
            created   TEXT NOT NULL DEFAULT (datetime('now')),
            updated   TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS knowledge (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            kind    TEXT NOT NULL,
            content TEXT NOT NULL,
            tags    TEXT DEFAULT '',
            source  TEXT DEFAULT 'user',
            created TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)
    await db.commit()
    log.info("Database initialised at %s", _DB_PATH)
