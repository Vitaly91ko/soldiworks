"""Knowledge base router."""
import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.database import get_db
from app.deps import current_user
from app.services import knowledge_service as kb

log = logging.getLogger(__name__)
router = APIRouter()


class KnowledgeEntry(BaseModel):
    kind: str
    content: dict
    tags: list[str] = []
    source: str = "user"


@router.post("/add", status_code=201)
async def add_entry(req: KnowledgeEntry, user: str = Depends(current_user),
                     db=Depends(get_db)):
    entry_id = await kb.save_entry(db, req.kind, req.content, req.tags, req.source)
    return {"id": entry_id}


@router.get("/search")
async def search(q: str, limit: int = 10, user: str = Depends(current_user),
                  db=Depends(get_db)):
    results = await kb.search_entries(db, q, limit=limit)
    return results


@router.get("/recent")
async def recent(limit: int = 20, user: str = Depends(current_user),
                  db=Depends(get_db)):
    return await kb.recent_entries(db, limit=limit)
