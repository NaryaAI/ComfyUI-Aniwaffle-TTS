"""Aniwaffle's HTTP API: the workspace's voices, and text in, 16-bit PCM out."""

from __future__ import annotations

import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import aiohttp
import requests

_OFFICIAL_URL = "https://aniwaffle.com"
BASE_URL = _OFFICIAL_URL
KEYS_URL = "https://aniwaffle.com/app/keys?utm_source=comfyui&utm_medium=referral&utm_campaign=integration-comfyui-app"
USER_AGENT = "ComfyUI-Aniwaffle-TTS"

# One request holds its connection until all of the audio exists (about a tenth of its length), so
# longer text runs as a background job. Free workspaces stop at 500 characters, well below this.
MAX_DIRECT_CHARS = 1000
JOB_POLL_SECONDS = 2.0
# How long to keep retrying a busy or unreachable service before giving up.
RETRY_SECONDS = 180.0
FIRST_PAUSE_SECONDS = 1.0


def _client_marker(manifest: Path) -> str | None:
    """Read only the version line we ship. Python 3.10 has no built-in TOML reader."""
    try:
        text = manifest.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    project = text.partition("[project]")[2].partition("\n[")[0]
    version = re.search(r'^version = "([0-9]+\.[0-9]+\.[0-9]+)"$', project, re.MULTILINE)
    if version and len(version[1]) <= 40:
        return f"comfyui/{version[1]}"
    return None


CLIENT = _client_marker(Path(__file__).with_name("pyproject.toml"))


class AniwaffleError(Exception):
    """A failure to show to the user. `status` is the HTTP status, when the API answered."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Speech:
    pcm: bytes  # signed 16-bit little-endian, channels interleaved
    sample_rate: int
    channels: int


def list_voices(key: str, timeout: float = 5.0) -> list[dict]:
    """The voices this key's workspace can use: built-in voices and its own."""
    try:
        response = requests.get(
            f"{BASE_URL}/v1/voices", headers=_headers(key), timeout=timeout, allow_redirects=False)
    except requests.RequestException as error:
        raise AniwaffleError(f"Could not reach Aniwaffle ({type(error).__name__}).") from error
    if response.status_code != 200:
        raise _error(response.status_code, response.content, response.headers)
    return response.json()["voices"]


async def synthesize(key: str, text: str, voice_id: str, model: str, sample_rate: int) -> Speech:
    body = {"text": text, "voice_id": voice_id, "model": model, "output_format": f"pcm_{sample_rate}"}
    # Every attempt sends the same key, so a retry after a lost response is not billed twice.
    headers = {**_headers(key), "Idempotency-Key": str(uuid.uuid4())}
    timeout = aiohttp.ClientTimeout(total=300, connect=15)
    async with aiohttp.ClientSession(headers=headers, timeout=timeout, trust_env=True) as session:
        if len(text) <= MAX_DIRECT_CHARS:
            pcm, delivered = await _send(session, "POST", "/v1/tts", body)
        else:
            job = json.loads((await _send(session, "POST", "/v1/tts/jobs", body))[0])
            while job["status"] != "completed":
                if job["status"] in ("failed", "expired"):
                    raise AniwaffleError(
                        f"Aniwaffle could not generate this text (request {job.get('request_id')}). "
                        "On the Free plan, keep each request within 500 characters.")
                await asyncio.sleep(JOB_POLL_SECONDS)
                job = json.loads((await _send(session, "GET", f"/v1/tts/jobs/{job['id']}"))[0])
            pcm, delivered = await _send(session, "GET", f"/v1/tts/jobs/{job['id']}/audio")
    return Speech(
        pcm=pcm,
        sample_rate=int(delivered.get("X-Audio-Format", body["output_format"]).rsplit("_", 1)[1]),
        channels=int(delivered.get("X-Audio-Channels", 1)))


async def _send(session: aiohttp.ClientSession, method: str, path: str, body: dict | None = None):
    """One API call, retried while the service is busy or unreachable. Returns (body, headers)."""
    # Identify only synthesis submissions. Session headers also go to polling and downloads.
    headers = {}
    url = BASE_URL + path
    if CLIENT and method == "POST" and url in (f"{_OFFICIAL_URL}/v1/tts", f"{_OFFICIAL_URL}/v1/tts/jobs"):
        headers["X-Aniwaffle-Client"] = CLIENT
    give_up = time.monotonic() + RETRY_SECONDS
    pause = FIRST_PAUSE_SECONDS
    while True:
        try:
            async with session.request(
                method, url, json=body, headers=headers, allow_redirects=False
            ) as response:
                content = await response.read()
                if 200 <= response.status < 300:
                    return content, response.headers
                error = _error(response.status, content, response.headers)
                wait = _retry_wait(response.status, content, response.headers)
        except (aiohttp.ClientError, asyncio.TimeoutError) as lost:
            error = AniwaffleError(f"Could not reach Aniwaffle ({type(lost).__name__}).")
            wait = 0.0
        if wait is None or time.monotonic() + max(wait, pause) > give_up:
            raise error
        await asyncio.sleep(max(wait, pause))
        pause = min(pause * 2, 15.0)


def _retry_wait(status: int, content: bytes, headers) -> float | None:
    """Seconds to wait at least before retrying, or None when a retry cannot help."""
    retry_after = headers.get("Retry-After", "")
    seconds = float(retry_after) if retry_after.isdigit() else 0.0
    if _json(content).get("retryable") is True or (status in (409, 429) and retry_after):
        return seconds
    if status >= 500 and not _json(content):  # a gateway page, not an answer from the API
        return seconds
    return None


def _error(status: int, content: bytes, headers) -> AniwaffleError:
    error = _json(content)
    message = error.get("detail") or f"Aniwaffle returned HTTP {status}."
    if status == 401:
        message += f" Check your API key in Settings > Aniwaffle, or create one at {KEYS_URL}"
    elif status == 402:
        message += " On the Free plan, also keep each request within 500 characters."
    request_id = error.get("request_id") or headers.get("X-Request-Id")
    reference = ", ".join(filter(None, [error.get("code"), request_id and f"request {request_id}"]))
    return AniwaffleError(f"{message} ({reference})" if reference else message, status)


def _json(content: bytes) -> dict:
    try:
        value = json.loads(content)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _headers(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
