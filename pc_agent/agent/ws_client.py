"""
WebSocket client that communicates with the backend.
Incoming messages are placed in an asyncio queue for the task runner.
Outgoing messages (screen frames, questions, results) are sent directly.
"""
import asyncio
import json
import logging
from typing import Any, Optional

import websockets
from websockets.exceptions import ConnectionClosed

log = logging.getLogger(__name__)


class BackendClient:
    def __init__(self, url: str, token: str) -> None:
        self.url = url
        self.token = token
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self.inbox: asyncio.Queue[dict] = asyncio.Queue()
        self._connected = asyncio.Event()

    async def run(self) -> None:
        """Maintain a persistent WebSocket connection with exponential back-off."""
        delay = 1.0
        while True:
            try:
                headers = {"Authorization": "Bearer " + self.token}
                async with websockets.connect(self.url, extra_headers=headers) as ws:
                    self._ws = ws
                    self._connected.set()
                    delay = 1.0
                    log.info("Connected to backend at %s", self.url)
                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                            await self.inbox.put(msg)
                        except json.JSONDecodeError:
                            log.warning("Received non-JSON message: %s", raw)
            except ConnectionClosed as exc:
                log.warning("Connection closed: %s – reconnecting in %.1fs", exc, delay)
            except OSError as exc:
                log.warning("Connection error: %s – reconnecting in %.1fs", exc, delay)
            finally:
                self._connected.clear()
                self._ws = None
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60.0)

    async def send(self, payload: dict) -> None:
        """Send a JSON message to the backend (no-op if not connected)."""
        await self._connected.wait()
        if self._ws is not None:
            try:
                await self._ws.send(json.dumps(payload))
            except ConnectionClosed:
                log.warning("Tried to send while connection was closing.")

    async def send_bytes(self, data: bytes) -> None:
        """Send raw bytes (e.g. screen frame JPEG) to the backend."""
        await self._connected.wait()
        if self._ws is not None:
            try:
                await self._ws.send(data)
            except ConnectionClosed:
                pass
