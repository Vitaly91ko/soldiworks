"""
Desktop controller – thin wrapper around pyautogui + subprocess.
Provides typed helpers used by the task runner.
"""
import asyncio
import logging
import subprocess
from typing import Any

log = logging.getLogger(__name__)

# Guard: pyautogui may not be installed in CI/headless environments
try:
    import pyautogui  # type: ignore
    _HAS_GUI = True
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
except Exception:
    _HAS_GUI = False
    log.warning("pyautogui not available – desktop control disabled.")


class DesktopController:
    """Execute GUI actions on the local desktop."""

    async def _run(self, fn, *args, **kwargs) -> Any:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))

    async def move(self, x: int, y: int, duration: float = 0.2) -> None:
        if _HAS_GUI:
            await self._run(pyautogui.moveTo, x, y, duration)

    async def click(self, x: int, y: int, button: str = "left") -> None:
        if _HAS_GUI:
            await self._run(pyautogui.click, x, y, button=button)

    async def double_click(self, x: int, y: int) -> None:
        if _HAS_GUI:
            await self._run(pyautogui.doubleClick, x, y)

    async def type_text(self, text: str, interval: float = 0.03) -> None:
        if _HAS_GUI:
            await self._run(pyautogui.typewrite, text, interval=interval)

    async def hotkey(self, *keys: str) -> None:
        if _HAS_GUI:
            await self._run(pyautogui.hotkey, *keys)

    async def screenshot(self) -> bytes | None:
        """Return a JPEG screenshot as bytes."""
        import io
        from PIL import ImageGrab, Image
        try:
            img = await asyncio.get_event_loop().run_in_executor(None, ImageGrab.grab)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=75)
            return buf.getvalue()
        except Exception as exc:
            log.debug("screenshot failed: %s", exc)
            return None

    async def launch(self, *cmd: str) -> subprocess.Popen:
        """Launch an application without blocking."""
        proc = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: subprocess.Popen(list(cmd), stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE),
        )
        log.info("Launched process: %s (pid=%d)", cmd[0], proc.pid)
        return proc

    async def run_shell(self, cmd: str, timeout: int = 30) -> tuple[int, str, str]:
        """Run a shell command and return (returncode, stdout, stderr)."""
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return proc.returncode or 0, stdout.decode(), stderr.decode()  # type: ignore[arg-type]
        except asyncio.TimeoutError:
            proc.kill()
            return -1, "", "Timeout"
