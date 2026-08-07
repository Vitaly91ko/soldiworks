"""LLM service – wraps OpenAI (or Ollama-compatible) completions."""
import logging
import os
from typing import Any

log = logging.getLogger(__name__)

_OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
_OLLAMA_URL = os.getenv("OLLAMA_URL", "")          # e.g. http://localhost:11434
_MODEL = os.getenv("LLM_MODEL", "gpt-4o")


async def chat_complete(messages: list[dict], context_docs: list[dict] | None = None) -> str:
    """
    Send a chat completion request.
    If OLLAMA_URL is set, use Ollama; otherwise use OpenAI.
    context_docs are injected as a system message suffix.
    """
    full_messages = list(messages)

    if context_docs:
        ctx_text = "\n\n".join(
            f"[Memory {d['id']}] {d['kind']}: {d['content']}"
            for d in context_docs
        )
        full_messages.insert(0, {
            "role": "system",
            "content": (
                "You are SoldiWorks AI, a personal assistant that controls the user's PC "
                "and helps with FreeCAD parametric modelling. "
                "Use the following past knowledge to inform your response:\n\n" + ctx_text
            ),
        })
    else:
        full_messages.insert(0, {
            "role": "system",
            "content": (
                "You are SoldiWorks AI, a personal assistant that controls the user's PC "
                "and helps with FreeCAD parametric modelling. "
                "When asked to perform an action, respond with a JSON task object."
            ),
        })

    if _OLLAMA_URL:
        return await _ollama_complete(full_messages)
    return await _openai_complete(full_messages)


async def _openai_complete(messages: list[dict]) -> str:
    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=_OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model=_MODEL,
            messages=messages,  # type: ignore[arg-type]
        )
        return response.choices[0].message.content or ""
    except Exception as exc:
        log.error("OpenAI error: %s", exc)
        return "I'm sorry, I encountered an error processing your request. Please try again."


async def _ollama_complete(messages: list[dict]) -> str:
    import aiohttp
    payload = {"model": _MODEL, "messages": messages, "stream": False}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{_OLLAMA_URL}/api/chat", json=payload
            ) as resp:
                data = await resp.json()
                return data.get("message", {}).get("content", "")
    except Exception as exc:
        log.error("Ollama error: %s", exc)
        return "I'm sorry, I encountered an error processing your request. Please try again."
