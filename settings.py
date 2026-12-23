"""The API key: read from the environment, or saved from ComfyUI's settings page.

The key never becomes a node input, because ComfyUI writes node inputs into workflow files and into
the metadata of the images, videos and audio it saves. It is stored in a `__` user directory, which
ComfyUI's file endpoints do not serve, and no route here returns it.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import folder_paths
from aiohttp import web
from server import PromptServer

from .client import KEYS_URL, AniwaffleError
from .voices import voices

KEY_ENV = "ANIWAFFLE_API_KEY"


def _key_file() -> Path:
    return Path(folder_paths.get_system_user_directory("aniwaffle")) / "api_key"


def _saved_key() -> str:
    try:
        return _key_file().read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


def api_key() -> str:
    """The key in use, or "" when none is set. The environment wins over the saved key."""
    return os.environ.get(KEY_ENV, "").strip() or _saved_key()


def require_api_key() -> str:
    key = api_key()
    if not key:
        raise AniwaffleError(
            f"No Aniwaffle API key. Add one in Settings > Aniwaffle, or set {KEY_ENV} before starting ComfyUI. "
            f"Create a key at {KEYS_URL}")
    return key


def save_key(key: str) -> None:
    path = _key_file()
    if not key:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)  # so that the mode below applies
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as file:
        file.write(key)


def _status() -> dict:
    if os.environ.get(KEY_ENV, "").strip():
        return {"source": "environment"}
    return {"source": "saved" if _saved_key() else None}


@PromptServer.instance.routes.get("/aniwaffle/key")
async def get_key_status(request: web.Request) -> web.Response:
    return web.json_response(_status())


@PromptServer.instance.routes.post("/aniwaffle/key")
async def post_key(request: web.Request) -> web.Response:
    """Save a key after checking it with Aniwaffle; an empty key removes the saved one."""
    try:
        key = (await request.json())["key"].strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        return web.json_response({"error": "Send JSON with a key."}, status=400)
    if not key.isascii() or not key.isprintable() or " " in key:
        return web.json_response({"error": "That does not look like an API key."}, status=400)
    try:
        if key:
            await asyncio.to_thread(voices.load, key)
        save_key(key)
    except AniwaffleError as error:
        message = "Aniwaffle did not accept this key." if error.status == 401 else str(error)
        return web.json_response({"error": message}, status=400)
    return web.json_response(_status())
