"""
PC Agent – Main entry point.
Connects to the backend via WebSocket, executes tasks, streams the screen,
and maintains a local knowledge base for continuous learning.
"""
import asyncio
import json
import logging
import os
import sys

from dotenv import load_dotenv

from agent.task_runner import TaskRunner
from agent.screen_streamer import ScreenStreamer
from agent.memory import MemoryStore
from agent.ws_client import BackendClient

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
)
log = logging.getLogger("pc_agent")


async def main() -> None:
    backend_url = os.getenv("BACKEND_WS_URL", "ws://localhost:8000/ws/agent")
    api_token = os.getenv("AGENT_TOKEN", "")

    memory = MemoryStore()
    await memory.init()

    client = BackendClient(backend_url, api_token)
    streamer = ScreenStreamer(client)
    runner = TaskRunner(client, memory, streamer)

    log.info("Starting PC Agent – connecting to %s", backend_url)
    async with asyncio.TaskGroup() as tg:
        tg.create_task(client.run())
        tg.create_task(streamer.run())
        tg.create_task(runner.run())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Agent stopped by user.")
        sys.exit(0)
