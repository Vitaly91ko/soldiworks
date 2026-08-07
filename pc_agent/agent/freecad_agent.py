"""
FreeCAD integration – drives FreeCAD via its Python API (when embedded)
or via a macro file executed by the FreeCAD CLI.

When running inside FreeCAD's embedded Python the `FreeCAD` module is
available directly.  Otherwise, we serialise commands to a temporary macro
and invoke FreeCAD in headless mode.
"""
import asyncio
import json
import logging
import os
import subprocess
import tempfile
import textwrap
from typing import Any

log = logging.getLogger(__name__)

_FREECAD_BIN = os.getenv("FREECAD_BIN", "freecadcmd")


# ── Macro template ─────────────────────────────────────────────────────────────

_MACRO_TEMPLATE = textwrap.dedent("""\
    import FreeCAD, Part, Sketcher
    import json, sys

    doc = FreeCAD.newDocument("SoldiWorksDoc")

    {body}

    doc.recompute()
    doc.save("{output_path}")
    print(json.dumps({{"status": "ok", "file": "{output_path}"}}))
""")


class FreeCADAgent:
    """High-level helpers for common parametric modelling operations."""

    # ── Internal helpers ───────────────────────────────────────────────────────

    async def _run_macro(self, body: str, output_path: str) -> dict:
        """Write a macro to a temp file and run it with FreeCAD CLI."""
        macro = _MACRO_TEMPLATE.format(body=body, output_path=output_path)
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w",
                                        delete=False) as f:
            f.write(macro)
            macro_path = f.name
        try:
            proc = await asyncio.create_subprocess_exec(
                _FREECAD_BIN, macro_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            stdout_str = stdout.decode()
            # Look for the JSON result line
            for line in stdout_str.splitlines():
                try:
                    result = json.loads(line)
                    return result
                except json.JSONDecodeError:
                    continue
            return {"status": "error", "stderr": stderr.decode(), "stdout": stdout_str}
        except asyncio.TimeoutError:
            return {"status": "error", "detail": "FreeCAD timed out"}
        finally:
            os.unlink(macro_path)

    # ── Public API ─────────────────────────────────────────────────────────────

    async def create_box(self, length: float, width: float, height: float,
                         output_path: str = "/tmp/box.FCStd") -> dict:
        body = textwrap.dedent(f"""\
            box = doc.addObject("Part::Box", "Box")
            box.Length = {length}
            box.Width  = {width}
            box.Height = {height}
        """)
        return await self._run_macro(body, output_path)

    async def create_cylinder(self, radius: float, height: float,
                               output_path: str = "/tmp/cylinder.FCStd") -> dict:
        body = textwrap.dedent(f"""\
            cyl = doc.addObject("Part::Cylinder", "Cylinder")
            cyl.Radius = {radius}
            cyl.Height = {height}
        """)
        return await self._run_macro(body, output_path)

    async def run_custom_macro(self, code: str,
                                output_path: str = "/tmp/custom.FCStd") -> dict:
        """
        Execute arbitrary FreeCAD Python code provided by the LLM.

        SECURITY WARNING: This method runs arbitrary Python code on the host
        machine.  Only call it with code that has been reviewed or explicitly
        approved by the local user.  The task runner calls this only when the
        task action 'freecad_macro' is sent; operators should consider
        restricting who can send tasks via the JWT / AGENT_TOKEN controls.
        """
        return await self._run_macro(code, output_path)
