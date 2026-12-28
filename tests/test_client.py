import asyncio
import json

import pytest
from pack.client import AniwaffleError, synthesize

PCM = {"X-Audio-Format": "pcm_24000", "X-Audio-Channels": "1"}


def error(code, retryable=False, detail="Something is wrong."):
    return json.dumps({"code": code, "retryable": retryable, "detail": detail, "request_id": "rq_1"}).encode()


def job(status):
    return json.dumps({"id": "j1", "status": status, "request_id": "rq_1"}).encode()


def speak(text="Hi", rate=24000):
    return asyncio.run(synthesize("secret", text, "v1", "waffle:0.1-preview", rate))


def test_short_text_is_one_request(api):
    api.replies = [(200, {"X-Audio-Format": "pcm_48000", "X-Audio-Channels": "2"}, b"\0" * 8)]
    speech = speak(rate=48000)
    assert (speech.pcm, speech.sample_rate, speech.channels) == (b"\0" * 8, 48000, 2)
    [(method, path, headers, body)] = api.requests
    assert (method, path, headers["Authorization"]) == ("POST", "/v1/tts", "Bearer secret")
    assert json.loads(body) == {
        "text": "Hi", "voice_id": "v1", "model": "waffle:0.1-preview", "output_format": "pcm_48000"}


def test_long_text_is_a_job(api):
    api.replies = [(202, {}, job("queued")), (200, {}, job("running")), (200, {}, job("completed")), (200, PCM, b"\1\0")]
    assert speak("あ" * 1001).pcm == b"\1\0"
    assert [r[:2] for r in api.requests] == [
        ("POST", "/v1/tts/jobs"), ("GET", "/v1/tts/jobs/j1"), ("GET", "/v1/tts/jobs/j1"),
        ("GET", "/v1/tts/jobs/j1/audio")]


def test_failed_job_explains_the_free_limit(api):
    api.replies = [(202, {}, job("queued")), (200, {}, job("failed"))]
    with pytest.raises(AniwaffleError, match="500 characters"):
        speak("あ" * 1001)


@pytest.mark.parametrize("first", [
    None,  # connection lost, perhaps after the audio was generated
    (429, {"Retry-After": "0"}, error("rate_limited", True)),
    (409, {"Retry-After": "0"}, error("idempotency_in_progress")),
    (524, {}, b"<html>gateway timeout</html>"),
])
def test_retry_repeats_the_same_request(api, first):
    api.replies = [first, (200, PCM, b"\0\0")]
    speak()
    one, two = api.requests
    assert one[3] == two[3]
    assert one[2]["Idempotency-Key"] == two[2]["Idempotency-Key"]


@pytest.mark.parametrize("status, code, hint", [
    (400, "invalid_request", "Something is wrong. (invalid_request, request rq_1)"),
    (401, "unauthorized", "Settings > Aniwaffle"),
    (402, "insufficient_credit", "500 characters"),
    (500, "provider_error", "provider_error"),
])
def test_final_errors_are_not_retried(api, status, code, hint):
    api.replies = [(status, {}, error(code))]
    with pytest.raises(AniwaffleError) as raised:
        speak()
    assert hint in str(raised.value)
    assert "secret" not in str(raised.value)
    assert len(api.requests) == 1


def test_gives_up_when_the_service_stays_busy(api, monkeypatch):
    monkeypatch.setattr("pack.client.RETRY_SECONDS", 5)
    api.replies = [(429, {"Retry-After": "60"}, error("rate_limited", True))]
    with pytest.raises(AniwaffleError, match="rate_limited"):
        speak()


def test_key_is_not_sent_to_a_redirect_target(api):
    api.replies = [(307, {"Location": f"{api.url}/elsewhere"}, b"")]
    with pytest.raises(AniwaffleError, match="307"):
        speak()
    assert len(api.requests) == 1


def test_version_is_read_from_this_node_pack(tmp_path, monkeypatch, api):
    from pack import client

    path = tmp_path / "pyproject.toml"
    assert client._client_marker(path) is None
    path.write_text('[project]\nversion = "1.2.10"\n[tool.other]\nversion = "9.9.9"\n')
    assert client._client_marker(path) == "comfyui/1.2.10"
    path.write_text('[project]\nversion = "invalid value"\n[tool.other]\nversion = "9.9.9"\n')
    assert client._client_marker(path) is None
    monkeypatch.setattr(client, "CLIENT", None)
    monkeypatch.setattr(client, "_OFFICIAL_URL", api.url)
    api.replies = [(200, PCM, b"\0\0")]
    speak()
    assert "X-Aniwaffle-Client" not in api.requests[0][2]


def test_client_version_only_on_official_synthesis_submissions(api, monkeypatch):
    from pathlib import Path

    from pack import client

    root = Path(client.__file__).parent
    version = "0.1.3"
    assert f'version = "{version}"' in (root / "pyproject.toml").read_text().splitlines()
    monkeypatch.setattr(client, "_OFFICIAL_URL", api.url)
    api.replies = [
        (200, {}, b'{"voices": []}'), (200, PCM, b"\0\0"),
        (202, {}, job("queued")), (200, {}, job("completed")), (200, PCM, b"\0\0")]
    assert client.list_voices("secret") == []
    speak()
    speak("a" * 1001)
    assert len(api.requests) == 5
    identified = [(m, p) for m, p, h, _ in api.requests if "X-Aniwaffle-Client" in h]
    assert identified == [("POST", "/v1/tts"), ("POST", "/v1/tts/jobs")]
    for method, path, headers, _ in api.requests:
        if method == "POST":
            assert headers["X-Aniwaffle-Client"] == f"comfyui/{version}"
        else:
            assert "X-Aniwaffle-Client" not in headers
        assert headers["Authorization"] == "Bearer secret"
        assert headers["User-Agent"] == client.USER_AGENT
        assert "?" not in path
    assert client.KEYS_URL in (root / "web/settings.js").read_text(encoding="utf-8")


def test_no_marker_on_other_hosts_or_following_redirects(api):
    api.replies = [(200, PCM, b"\0\0"), (302, {"Location": api.url + "/elsewhere"}, b"")]
    speak()
    with pytest.raises(AniwaffleError):
        speak()
    assert len(api.requests) == 2
    assert all("X-Aniwaffle-Client" not in request[2] for request in api.requests)


def test_no_client_marker_on_custom_host_including_long_text(api):
    from pack import client

    api.replies = [
        (200, {}, b'{"voices": []}'), (200, PCM, b"\0\0"),
        (202, {}, job("queued")), (200, {}, job("completed")), (200, PCM, b"\0\0")]
    client.list_voices("secret")
    speak()
    speak("a" * 1001)
    assert len(api.requests) == 5
    assert all("X-Aniwaffle-Client" not in h for _, _, h, _ in api.requests)


def test_other_post_endpoints_do_not_inherit_the_marker(api, monkeypatch):
    import aiohttp
    from pack import client

    monkeypatch.setattr(client, "_OFFICIAL_URL", api.url)
    api.replies = [(200, {}, b"{}")]

    async def call():
        async with aiohttp.ClientSession(headers=client._headers("secret")) as session:
            await client._send(session, "POST", "/v1/tts/jobs/j1")

    asyncio.run(call())
    assert "X-Aniwaffle-Client" not in api.requests[0][2]


def test_submission_retry_preserves_marker_and_idempotency(api, monkeypatch):
    from pack import client

    monkeypatch.setattr(client, "_OFFICIAL_URL", api.url)
    api.replies = [(429, {"Retry-After": "0"}, error("busy", True)), (200, PCM, b"\0\0")]
    speak()
    first, second = [h for _, _, h, _ in api.requests]
    assert first["X-Aniwaffle-Client"] == second["X-Aniwaffle-Client"] == client.CLIENT
    assert first["Idempotency-Key"] == second["Idempotency-Key"]
