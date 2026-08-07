"""
Screen streamer – captures the desktop at a configurable FPS and sends
JPEG-compressed frames to the backend over WebSocket.
"""
import asyncio
import io
import logging
import os

from PIL import Image, ImageGrab

log = logging.getLogger(__name__)

_FPS = float(os.getenv("STREAM_FPS", "5"))
_QUALITY = int(os.getenv("STREAM_QUALITY", "60"))   # JPEG quality 1-95
_SCALE = float(os.getenv("STREAM_SCALE", "0.5"))     # downscale factor


class ScreenStreamer:
    def __init__(self, client) -> None:
        self.client = client
        self._active = True

    def stop(self) -> None:
        self._active = False

    async def run(self) -> None:
        interval = 1.0 / _FPS
        log.info("Screen streamer started – %.1f FPS, quality=%d, scale=%.1f",
                 _FPS, _QUALITY, _SCALE)
        while self._active:
            try:
                frame = await asyncio.get_event_loop().run_in_executor(
                    None, self._capture_frame
                )
                if frame:
                    await self.client.send_bytes(frame)
            except Exception as exc:
                log.debug("Frame capture error: %s", exc)
            await asyncio.sleep(interval)

    def _capture_frame(self) -> bytes | None:
        try:
            img: Image.Image = ImageGrab.grab()
            if _SCALE != 1.0:
                new_size = (int(img.width * _SCALE), int(img.height * _SCALE))
                img = img.resize(new_size, Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=_QUALITY)
            return buf.getvalue()
        except Exception as exc:
            log.debug("Screenshot failed: %s", exc)
            return None
