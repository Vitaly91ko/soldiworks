"""Chat router – user ↔ AI conversation with knowledge-base context."""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.database import get_db
from app.deps import current_user
from app.services import llm as llm_svc
from app.services import knowledge_service as kb

log = logging.getLogger(__name__)
router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    session: str = "default"


class TeachRequest(BaseModel):
    content: dict
    tags: list[str] = []


@router.post("/send")
async def send_message(req: ChatRequest, user: str = Depends(current_user),
                       db=Depends(get_db)):
    # Persist user message
    await db.execute(
        "INSERT INTO messages (role, content, session, created) VALUES (?, ?, ?, ?)",
        ("user", req.message, req.session, datetime.utcnow().isoformat()),
    )
    await db.commit()

    # Build history (last 20 messages)
    async with db.execute(
        "SELECT role, content FROM messages WHERE session = ? "
        "ORDER BY created DESC LIMIT 20",
        (req.session,),
    ) as cur:
        rows = await cur.fetchall()
    history = [{"role": r["role"], "content": r["content"]}
               for r in reversed(rows)]

    # Retrieve relevant knowledge
    context_docs = await kb.search_entries(db, req.message, limit=5)

    reply = await llm_svc.chat_complete(history, context_docs=context_docs)

    # Persist assistant reply
    await db.execute(
        "INSERT INTO messages (role, content, session, created) VALUES (?, ?, ?, ?)",
        ("assistant", reply, req.session, datetime.utcnow().isoformat()),
    )
    await db.commit()

    return {"reply": reply}


@router.get("/history")
async def get_history(session: str = "default", limit: int = 50,
                       user: str = Depends(current_user), db=Depends(get_db)):
    async with db.execute(
        "SELECT role, content, created FROM messages WHERE session = ? "
        "ORDER BY created ASC LIMIT ?",
        (session, limit),
    ) as cur:
        rows = await cur.fetchall()
    return [{"role": r["role"], "content": r["content"], "created": r["created"]}
            for r in rows]


@router.post("/teach")
async def teach(req: TeachRequest, user: str = Depends(current_user),
                db=Depends(get_db)):
    """Store a teaching entry in the knowledge base."""
    entry_id = await kb.save_entry(db, "lesson", req.content, req.tags)
    return {"id": entry_id, "detail": "Lesson saved."}
