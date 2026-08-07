"""Tasks router – create / query tasks sent to the PC agent."""
import json
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.database import get_db
from app.deps import current_user
from app.routers.ws import _send_to_agent

log = logging.getLogger(__name__)
router = APIRouter()


class TaskRequest(BaseModel):
    action: str
    params: dict = {}


@router.post("/create")
async def create_task(req: TaskRequest, user: str = Depends(current_user),
                       db=Depends(get_db)):
    task_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()
    await db.execute(
        "INSERT INTO tasks (task_id, action, params, status, created, updated) "
        "VALUES (?, ?, ?, 'pending', ?, ?)",
        (task_id, req.action, json.dumps(req.params), now, now),
    )
    await db.commit()

    sent = await _send_to_agent({
        "type": "task",
        "task_id": task_id,
        "action": req.action,
        "params": req.params,
    })

    if not sent:
        log.warning("Task %s queued but agent is not connected.", task_id)

    return {"task_id": task_id, "status": "pending", "agent_connected": sent}


@router.get("/list")
async def list_tasks(limit: int = 20, user: str = Depends(current_user),
                      db=Depends(get_db)):
    async with db.execute(
        "SELECT task_id, action, params, status, result, created, updated "
        "FROM tasks ORDER BY created DESC LIMIT ?",
        (limit,),
    ) as cur:
        rows = await cur.fetchall()
    return [
        {
            "task_id": r["task_id"],
            "action": r["action"],
            "params": json.loads(r["params"]),
            "status": r["status"],
            "result": json.loads(r["result"]) if r["result"] else None,
            "created": r["created"],
            "updated": r["updated"],
        }
        for r in rows
    ]


@router.get("/{task_id}")
async def get_task(task_id: str, user: str = Depends(current_user),
                    db=Depends(get_db)):
    async with db.execute(
        "SELECT task_id, action, params, status, result, created, updated "
        "FROM tasks WHERE task_id = ?",
        (task_id,),
    ) as cur:
        row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found.")
    return {
        "task_id": row["task_id"],
        "action": row["action"],
        "params": json.loads(row["params"]),
        "status": row["status"],
        "result": json.loads(row["result"]) if row["result"] else None,
        "created": row["created"],
        "updated": row["updated"],
    }
