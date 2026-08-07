"""
Task runner – the brain of the PC agent.
Reads tasks from the backend, executes them using the desktop controller or
FreeCAD agent, asks the backend when uncertain, and stores every interaction
in the local memory for continuous learning.
"""
import asyncio
import logging
import uuid
from typing import Any

from agent.desktop_controller import DesktopController
from agent.freecad_agent import FreeCADAgent
from agent.memory import MemoryStore
from agent.ws_client import BackendClient

log = logging.getLogger(__name__)


class TaskRunner:
    def __init__(self, client: BackendClient, memory: MemoryStore,
                 streamer) -> None:
        self.client = client
        self.memory = memory
        self.streamer = streamer
        self.desktop = DesktopController()
        self.freecad = FreeCADAgent()
        self._pending_questions: dict[str, asyncio.Future] = {}

    # ── Main loop ──────────────────────────────────────────────────────────────

    async def run(self) -> None:
        log.info("Task runner ready.")
        while True:
            msg = await self.client.inbox.get()
            await self._handle(msg)

    # ── Message dispatcher ─────────────────────────────────────────────────────

    async def _handle(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "task":
            asyncio.create_task(self._execute_task(msg))
        elif kind == "answer":
            self._deliver_answer(msg)
        elif kind == "lesson":
            await self._save_lesson(msg)
        elif kind == "stop":
            log.info("Stop signal received.")
        else:
            log.debug("Unknown message type: %s", kind)

    # ── Task execution ─────────────────────────────────────────────────────────

    async def _execute_task(self, msg: dict) -> None:
        task_id: str = msg.get("task_id", str(uuid.uuid4()))
        action: str = msg.get("action", "")
        params: dict = msg.get("params", {})

        log.info("Executing task %s: %s", task_id, action)
        await self.client.send({"type": "task_status", "task_id": task_id,
                                 "status": "running"})

        try:
            result = await self._dispatch_action(action, params, task_id)
            status = "done"
        except Exception as exc:
            result = {"error": str(exc)}
            status = "error"
            log.exception("Task %s failed", task_id)

        await self.memory.save("task", {
            "task_id": task_id, "action": action,
            "params": params, "result": result, "status": status,
        }, tags=[action])

        await self.client.send({"type": "task_status", "task_id": task_id,
                                 "status": status, "result": result})
        log.info("Task %s finished with status=%s", task_id, status)

    async def _dispatch_action(self, action: str, params: dict,
                                task_id: str) -> Any:
        if action == "click":
            await self.desktop.click(params["x"], params["y"],
                                      params.get("button", "left"))
            return {"done": True}

        if action == "type":
            await self.desktop.type_text(params["text"],
                                          params.get("interval", 0.03))
            return {"done": True}

        if action == "hotkey":
            await self.desktop.hotkey(*params["keys"])
            return {"done": True}

        if action == "shell":
            code, out, err = await self.desktop.run_shell(
                params["cmd"], params.get("timeout", 30))
            return {"returncode": code, "stdout": out, "stderr": err}

        if action == "launch":
            await self.desktop.launch(*params["cmd"])
            return {"done": True}

        if action == "freecad_box":
            return await self.freecad.create_box(
                params["length"], params["width"], params["height"],
                params.get("output", "/tmp/box.FCStd"))

        if action == "freecad_cylinder":
            return await self.freecad.create_cylinder(
                params["radius"], params["height"],
                params.get("output", "/tmp/cylinder.FCStd"))

        if action == "freecad_macro":
            return await self.freecad.run_custom_macro(
                params["code"], params.get("output", "/tmp/custom.FCStd"))

        # Unknown action: ask the user
        answer = await self._ask(task_id,
                                  f"I don't know how to perform action '{action}'. "
                                  f"Please guide me.")
        return {"guided_result": answer}

    # ── Question/answer protocol ───────────────────────────────────────────────

    async def _ask(self, task_id: str, question: str) -> str:
        question_id = str(uuid.uuid4())
        fut: asyncio.Future[str] = asyncio.get_running_loop().create_future()
        self._pending_questions[question_id] = fut

        await self.client.send({
            "type": "question",
            "task_id": task_id,
            "question_id": question_id,
            "text": question,
        })
        log.info("Waiting for user answer to question %s", question_id)
        return await asyncio.wait_for(fut, timeout=300)  # 5-minute timeout

    def _deliver_answer(self, msg: dict) -> None:
        qid = msg.get("question_id")
        answer = msg.get("text", "")
        fut = self._pending_questions.pop(qid, None)
        if fut and not fut.done():
            fut.set_result(answer)
        else:
            log.warning("Received answer for unknown question_id: %s", qid)

    # ── Lesson storage ─────────────────────────────────────────────────────────

    async def _save_lesson(self, msg: dict) -> None:
        content = msg.get("content", {})
        tags = msg.get("tags", [])
        row_id = await self.memory.save("lesson", content, tags=tags)
        await self.client.send({"type": "lesson_ack", "id": row_id})
        log.info("Lesson saved: id=%d", row_id)
