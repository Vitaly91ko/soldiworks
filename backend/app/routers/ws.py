"""
WebSocket router.
Two types of clients connect here:
  - The PC agent  (path /ws/agent)  – authenticated with AGENT_TOKEN env var
  - Mobile/web clients (path /ws/client) – authenticated with user JWT
"""
import json
import logging
import os
from typing import Dict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

from app.security import decode_token

log = logging.getLogger(__name__)
router = APIRouter()

_AGENT_TOKEN = os.getenv("AGENT_TOKEN", "agent-secret-change-me")

# Active connections
_agent_ws: WebSocket | None = None
_client_connections: Dict[str, WebSocket] = {}


async def _broadcast_to_clients(payload: dict | bytes) -> None:
    dead = []
    for uid, ws in _client_connections.items():
        try:
            if isinstance(payload, bytes):
                await ws.send_bytes(payload)
            else:
                await ws.send_json(payload)
        except Exception:
            dead.append(uid)
    for uid in dead:
        _client_connections.pop(uid, None)


async def _send_to_agent(payload: dict) -> bool:
    global _agent_ws
    if _agent_ws is None:
        return False
    try:
        await _agent_ws.send_json(payload)
        return True
    except Exception:
        _agent_ws = None
        return False


@router.websocket("/ws/agent")
async def agent_ws(websocket: WebSocket, token: str = Query(...)):
    if token != _AGENT_TOKEN:
        await websocket.close(code=1008)
        return

    global _agent_ws
    # Close any existing agent connection cleanly before accepting the new one
    existing = _agent_ws
    if existing is not None:
        try:
            await existing.close(code=1001)
        except Exception:
            pass
        _agent_ws = None

    await websocket.accept()
    _agent_ws = websocket
    log.info("PC Agent connected.")

    try:
        while True:
            data = await websocket.receive()
            if "bytes" in data and data["bytes"]:
                # Screen frame – forward to all mobile clients
                await _broadcast_to_clients(data["bytes"])
            elif "text" in data and data["text"]:
                try:
                    msg = json.loads(data["text"])
                    await _broadcast_to_clients(msg)
                except json.JSONDecodeError:
                    pass
    except WebSocketDisconnect:
        log.info("PC Agent disconnected.")
    finally:
        _agent_ws = None


@router.websocket("/ws/client")
async def client_ws(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_token(token)
        username: str = payload.get("sub", "")
    except Exception:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    # Close any existing session for this username
    existing_client = _client_connections.pop(username, None)
    if existing_client is not None:
        try:
            await existing_client.close(code=1001)
        except Exception:
            pass
    _client_connections[username] = websocket
    log.info("Client '%s' connected.", username)

    try:
        while True:
            data = await websocket.receive_json()
            # Forward client commands to the agent
            forwarded = await _send_to_agent(data)
            if not forwarded:
                await websocket.send_json({"type": "error",
                                            "detail": "Agent not connected."})
    except WebSocketDisconnect:
        log.info("Client '%s' disconnected.", username)
    finally:
        _client_connections.pop(username, None)
