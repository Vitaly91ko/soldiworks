"""Auth router – register / login."""
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.database import get_db
from app.security import create_access_token, hash_password, verify_password

log = logging.getLogger(__name__)
router = APIRouter()


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register", status_code=201)
async def register(req: RegisterRequest, db=Depends(get_db)):
    hashed = hash_password(req.password)
    try:
        await db.execute(
            "INSERT INTO users (username, password, created) VALUES (?, ?, ?)",
            (req.username, hashed, datetime.utcnow().isoformat()),
        )
        await db.commit()
    except Exception:
        raise HTTPException(status_code=409, detail="Username already exists.")
    return {"detail": "User created."}


@router.post("/login")
async def login(req: LoginRequest, db=Depends(get_db)):
    async with db.execute(
        "SELECT id, password FROM users WHERE username = ?", (req.username,)
    ) as cur:
        row = await cur.fetchone()
    if not row or not verify_password(req.password, row["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    token = create_access_token({"sub": req.username})
    return {"access_token": token, "token_type": "bearer"}
