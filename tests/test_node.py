import asyncio
import json
import os
import stat
import sys
import time

import pytest
from conftest import InterruptProcessingException, interrupted, pack
from pack.client import AniwaffleError, Speech
from pack.voices import BUILT_IN, Voices


def listed(api, *voices):
    api.replies.append((200, {}, json.dumps({"voices": [
        {"id": id, "name": name, "commercial_use": use} for id, name, use in voices]}).encode()))


def test_menu_order_labels_and_lookup(api):
    listed(api, ("voice_aaaaaaaa1111", "Nagi", "unspecified"), ("builtin_voice_051", "Maki", "prohibited"),
           ("builtin_voice_062", "Nagi", "prohibited"), ("voice_b", "あかり", "unspecified"),
           ("builtin_voice_067", "Miharu", "allowed"))
    voices = Voices()
    assert voices.names("key") == [
        "Miharu", "Maki (non-commercial)", "Nagi (non-commercial)", "Nagi (aaaa1111)", "あかり"]
    assert voices.resolve("Nagi (non-commercial)") == voices.resolve("Nagi") == "builtin_voice_062"
    assert voices.resolve("Miharu (non-commercial)") == "builtin_voice_067"  # saved before the license changed
    assert voices.resolve("Nagi (aaaa1111)") == "voice_aaaaaaaa1111"
    assert voices.resolve("voice_b") == "voice_b"
    with pytest.raises(AniwaffleError, match="Kosei"):
        voices.resolve("Kosei")


def test_menu_survives_a_failed_refresh_and_does_not_retry_at_once(api):
    api.replies = [(503, {}, b"")]
    voices = Voices()
    assert voices.names("key") == voices.names("key") == Voices().names("")
    assert len(api.requests) == 1


def test_menu_needs_no_request_without_a_key(api):
    names = Voices().names("")
    assert len(names) == len(BUILT_IN) and names[:4] == ["Kohana", "Miharu", "Shiho", "Chinatsu (non-commercial)"]
    assert api.requests == []


def test_stereo_samples_are_split_into_channels():
    audio = pack.nodes.to_audio(Speech(b"\x00\x40\x00\xc0\x00\x20\x00\xe0", 48000, 2))
    assert audio["sample_rate"] == 48000
    assert audio["waveform"].tolist() == [[[0.5, 0.25], [-0.5, -0.25]]]


def test_cancel_stops_waiting():
    async def slow():
        await asyncio.sleep(30)

    async def run():
        asyncio.get_running_loop().call_later(0.1, interrupted.set)
        await pack.nodes._until_cancelled(slow())

    started = time.monotonic()
    try:
        with pytest.raises(InterruptProcessingException):
            asyncio.run(run())
    finally:
        interrupted.clear()
    assert time.monotonic() - started < 2


@pytest.fixture
def key_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules["folder_paths"], "get_system_user_directory", lambda name: str(tmp_path / f"__{name}"))
    monkeypatch.delenv("ANIWAFFLE_API_KEY", raising=False)
    return tmp_path / "__aniwaffle"


class Request:
    def __init__(self, body):
        self.body = body

    async def json(self):
        return self.body


def post(body):
    response = asyncio.run(pack.settings.post_key(Request(body)))
    return response.status, json.loads(response.text)


def test_key_is_checked_saved_privately_and_never_returned(api, key_dir):
    listed(api, ("builtin_voice_067", "Miharu", "allowed"))
    assert post({"key": " awp_good "}) == (200, {"source": "saved"})
    assert pack.settings.api_key() == "awp_good"
    if os.name == "posix":
        assert stat.S_IMODE((key_dir / "api_key").stat().st_mode) == 0o600
    assert post({"key": ""}) == (200, {"source": None})
    assert pack.settings.api_key() == ""


def test_rejected_key_is_not_saved(api, key_dir):
    api.replies = [(401, {}, b'{"code": "unauthorized", "detail": "Invalid API key."}')]
    assert post({"key": "awp_bad"}) == (400, {"error": "Aniwaffle did not accept this key."})
    assert pack.settings.api_key() == ""


@pytest.mark.parametrize("body", [{}, [], {"key": 1}, {"key": "a\nb"}, {"key": "キー"}])
def test_malformed_keys_are_refused(api, key_dir, body):
    assert post(body)[0] == 400
    assert api.requests == []


def test_environment_key_wins(key_dir, monkeypatch):
    pack.settings.save_key("awp_saved")
    monkeypatch.setenv("ANIWAFFLE_API_KEY", "awp_env")
    assert pack.settings.api_key() == "awp_env"
    assert pack.settings._status() == {"source": "environment"}


def test_missing_key_says_where_to_add_it(key_dir):
    with pytest.raises(AniwaffleError, match="Settings > Aniwaffle"):
        pack.settings.require_api_key()
