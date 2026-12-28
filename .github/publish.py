"""Publish the reviewed Registry archive without passing credentials to a CLI."""

import hashlib
import http.client
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import tomllib

REPO = "NaryaAI/ComfyUI-Aniwaffle-TTS"
NODE = "aniwaffle-tts"
PUBLISHER = "aniwaffle"
VERSION = "0.1.3"
# Refresh these together from a locally validated comfy-cli ZIP for the next release.
ZIP_TIME = (2026, 12, 28, 8, 40, 12)
ZIP_SHA256 = "eb7c9d037cd00956d152d4a482ca732c388d5177374ca325f1f4cb28dc798b21"
API = "api.comfy.org"
VERSIONS = f"/nodes/{NODE}/versions"


def require(condition):
    if not condition:
        raise ValueError("Release guard failed")


def verify_context():
    sha = os.environ["REVIEWED_SHA"]
    require(sys.version_info[:3] == (3, 11, 18))
    require(re.fullmatch("[0-9a-f]{40}", sha))
    require(os.environ["GITHUB_REPOSITORY"].casefold() == REPO.casefold())
    require(os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch")
    require(os.environ["GITHUB_REF"] == "refs/heads/main")
    workflow = f"{os.environ['GITHUB_REPOSITORY']}/.github/workflows/publish.yml@refs/heads/main"
    require(os.environ["GITHUB_WORKFLOW_REF"] == workflow)
    require(os.environ["GITHUB_RUN_ATTEMPT"] == "1")
    require(os.environ["GITHUB_WORKFLOW_SHA"] == os.environ["GITHUB_SHA"] == sha)


def build_zip():
    # Use the tracked files of this pack only. Never fall back to walking a workspace.
    names = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name in sorted(filter(None, names)):
            if name.startswith((".github/", "docs/", "tests/")) or name in {".gitignore", ".comfyignore"}:
                continue
            path = Path(name)
            require(path.is_file() and not path.is_symlink())
            data = path.read_bytes()
            if name in {"README.md", "README.ja.md"}:
                prefix = b"utm_source=github&utm_medium=referral&utm_campaign=integration-comfyui-"
                require(data.count(prefix) == 4)
                data = data.replace(prefix, prefix.replace(b"github", b"comfyui"))
            # Match the approved archive down to entry times and file modes.
            entry = zipfile.ZipInfo(name, ZIP_TIME)
            entry.external_attr = 0o100600 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    return output.getvalue()


def metadata(data):
    require(hashlib.sha256(data).hexdigest() == ZIP_SHA256)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        config = tomllib.loads(archive.read("pyproject.toml").decode())
    project, comfy = config["project"], config["tool"]["comfy"]
    require((project["name"], project["version"], comfy["PublisherId"]) == (NODE, VERSION, PUBLISHER))
    require(project["classifiers"] == ["Operating System :: OS Independent"])
    require(project["urls"]["Repository"] == f"https://github.com/{REPO}")
    # Same fields as comfy-cli 1.33.0 RegistryAPI.publish_node_version for this node.
    platforms = {
        "supported_os": ["OS Independent"],
        "supported_accelerators": [],
        "supported_comfyui_version": comfy["requires-comfyui"],
        "supported_comfyui_frontend_version": "",
    }
    return {
        "node": {
            "id": NODE, "name": comfy["DisplayName"], "description": project["description"],
            "repository": project["urls"]["Repository"], "icon": comfy["Icon"], "banner_url": "",
            "license": json.dumps(project["license"]), **platforms,
        },
        "node_version": {"version": VERSION, "dependencies": project["dependencies"], **platforms},
    }


def request(method, host, target, status, body=None, content_type="application/json"):
    # A single HTTPS request. No proxy environment, redirects, automatic retries or body logging.
    connection = http.client.HTTPSConnection(host, timeout=45)
    try:
        headers = {"Content-Type": content_type, "User-Agent": f"{NODE}/{VERSION}"}
        connection.request(method, target, body=body, headers=headers)
        response = connection.getresponse()
        require(response.status == status)
        if method != "PUT":
            raw = response.read(1024 * 1024 + 1)
            require(len(raw) <= 1024 * 1024)
            return json.loads(raw)
    finally:
        connection.close()


def prepare(path):
    require("REGISTRY_ACCESS_TOKEN" not in os.environ)
    data = build_zip()
    metadata(data)
    versions = request("GET", API, VERSIONS, 200)
    require(isinstance(versions, list) and versions)
    require(all(v["version"] != VERSION for v in versions))
    with path.open("xb") as out:
        out.write(data)
    print("Verified Registry ZIP", ZIP_SHA256)


def publish(path):
    token = os.environ.pop("REGISTRY_ACCESS_TOKEN")
    require(token and token.isprintable() and not any(c.isspace() for c in token))
    data = path.read_bytes()
    payload = metadata(data)
    payload["personal_access_token"] = token
    result = request("POST", API, f"/publishers/{PUBLISHER}{VERSIONS}", 201, json.dumps(payload).encode())
    require(result["node_version"]["version"] == VERSION)
    url = urlsplit(result["signedUrl"])
    require(url.scheme == "https" and url.netloc == "storage.googleapis.com" and not url.fragment)
    require(re.fullmatch(r"/[a-z0-9._-]+/" + re.escape(f"{PUBLISHER}/{NODE}/{VERSION}/node.zip"), url.path))
    query = parse_qs(url.query)
    require(query.get("Signature") or query.get("X-Goog-Signature"))
    require(token not in result["signedUrl"])
    request("PUT", url.netloc, f"{url.path}?{url.query}", 200, data, "application/zip")
    print("Upload accepted. Check Registry status before announcing availability.")


def main():
    try:
        verify_context()
        path = Path(os.environ["RUNNER_TEMP"]) / "aniwaffle-registry.zip"
        {"prepare": prepare, "publish": publish}[sys.argv[1]](path)
    except Exception:  # noqa: BLE001 - never print a Registry error body or a signed URL
        # Exceptions and upstream responses can contain a token or signed URL.
        print("Stopped. Check the Registry version and run status before taking any further action.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
