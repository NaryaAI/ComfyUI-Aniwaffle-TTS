"""Loads the node pack with small stand-ins for ComfyUI's modules, and a local stand-in for the API."""

import importlib.util
import sys
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
interrupted = threading.Event()


class InterruptProcessingException(BaseException):
    pass


class _Anything:
    """Stands in for schema classes: any attribute, any call."""

    def __getattr__(self, name):
        return _Anything()

    def __call__(self, *args, **kwargs):
        return _Anything()


class _Routes:
    def get(self, path):
        return lambda handler: handler

    post = get


def _module(name, **attributes):
    module = types.ModuleType(name)
    module.__dict__.update(attributes)
    sys.modules[name] = module
    return module


def _load():
    io = _Anything()
    io.ComfyNode = object
    io.NodeOutput = lambda *values: values
    _module("comfy_api")
    _module("comfy_api.latest", ComfyExtension=object, io=io)
    management = _module(
        "comfy.model_management", processing_interrupted=interrupted.is_set,
        InterruptProcessingException=InterruptProcessingException)
    _module("comfy", model_management=management)
    _module("folder_paths", get_system_user_directory=lambda name: "")
    _module("server", PromptServer=types.SimpleNamespace(instance=types.SimpleNamespace(routes=_Routes())))
    spec = importlib.util.spec_from_file_location("pack", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
    pack = importlib.util.module_from_spec(spec)
    sys.modules["pack"] = pack
    spec.loader.exec_module(pack)
    return pack


pack = _load()


@pytest.fixture
def api(monkeypatch):
    """A scripted API: set `api.replies` to (status, headers, body) tuples; read `api.requests`."""
    state = types.SimpleNamespace(replies=[], requests=[])

    class Handler(BaseHTTPRequestHandler):
        def _reply(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            state.requests.append((self.command, self.path, dict(self.headers), body))
            reply = state.replies.pop(0)
            if reply is None:  # a lost connection
                self.close_connection = True
                return
            status, headers, content = reply
            self.send_response(status)
            for name, value in {"Content-Length": str(len(content)), **headers}.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(content)

        do_GET = do_POST = _reply

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    state.url = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setattr(pack.client, "BASE_URL", state.url)
    monkeypatch.setattr(pack.client, "FIRST_PAUSE_SECONDS", 0.01)
    monkeypatch.setattr(pack.client, "JOB_POLL_SECONDS", 0.01)
    yield state
    server.shutdown()
    server.server_close()
