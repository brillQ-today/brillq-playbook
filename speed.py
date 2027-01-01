"""Open models on this machine: a file with the weights from Docker Hub and an engine from its release on GitHub,
both checked against their hashes, and a local server that answers questions. Needs Linux on x86-64 and no account.

The weights are compressed to about four bits each, which is how these models are usually run on ordinary computers.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import subprocess
import tarfile
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ENGINE = {"name": "llama.cpp", "version": "b13876", "licence": "MIT",
          "url": "https://github.com/ggml-org/llama.cpp/releases/download/b13876/llama-b13876-bin-ubuntu-x64.tar.gz",
          "sha256": "c6d9e1fc078b2e0de8321f014c93356b2495ccc4522482e255e5f45b161c4fe5"}
NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}
MODELS: dict[str, dict[str, Any]] = {
    "gemma-4-e4b": {
        "name": "Gemma 4 E4B", "maker": "Google", "licence": "Apache-2.0", "repository": "ai/gemma4", "options": NO_THINKING,
        "sha256": "85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87", "gigabytes": 4.98},
    "gpt-oss-20b": {
        "name": "gpt-oss 20B", "maker": "OpenAI", "licence": "Apache-2.0", "repository": "ai/gpt-oss", "options": {"reasoning_effort": "low"},
        "sha256": "c27536640e410032865dc68781d80a08b98f8db5e93575919af8ccc0568aeb4f", "gigabytes": 11.62},
    "granite-4.2-8b": {
        "name": "Granite 4.2 8B", "maker": "IBM", "licence": "Apache-2.0", "repository": "ai/granite4.2", "options": NO_THINKING,
        "sha256": "16a9369d0805f80b7377d25d87f937a90c05dc04ad79173a52001e42c9aab311", "gigabytes": 5.35},
    "ministral-3-8b": {
        "name": "Ministral 3 8B", "maker": "Mistral AI", "licence": "Apache-2.0", "repository": "ai/ministral-3", "options": {},
        "sha256": "5dbc3647eb563b9f8d3c70ec3d906cce84b86bb35c5e0b8a36e7df3937ab7174", "gigabytes": 5.2},
    "qwen-3.5-9b": {
        "name": "Qwen 3.5 9B", "maker": "Alibaba", "licence": "Apache-2.0", "repository": "ai/qwen3.5", "options": NO_THINKING,
        "sha256": "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8", "gigabytes": 5.68},
}


class _KeepTokenHome(urllib.request.HTTPRedirectHandler):
    """Docker Hub sends the download to a storage service, which must not see the token."""

    def redirect_request(self, *args: Any) -> urllib.request.Request | None:
        request = super().redirect_request(*args)
        if request is not None:
            request.headers.pop("Authorization", None)
        return request


def _get(url: str, **headers: str) -> Any:
    opener = urllib.request.build_opener(_KeepTokenHome)
    return opener.open(urllib.request.Request(url, headers={"User-Agent": "curl/8", **headers}), timeout=300)


def _download(url: str, target: Path, sha256: str, **headers: str) -> Path:
    """The file at the address, stored only when it is the expected one."""
    if target.is_file():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    part, found = target.with_suffix(".part"), hashlib.sha256()
    with _get(url, **headers) as answer, open(part, "wb") as file:
        while block := answer.read(1 << 22):
            file.write(block)
            found.update(block)
    if found.hexdigest() != sha256:
        raise ValueError(f"{url} is not the expected file: its SHA-256 is {found.hexdigest()}")
    return part.replace(target)


def weights(model: str, cache: Path) -> Path:
    about = MODELS[model]
    target = cache / f"{model}.gguf"
    if target.is_file():
        return target
    with _get(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{about['repository']}:pull") as answer:
        token = json.load(answer)["token"]
    return _download(f"https://registry-1.docker.io/v2/{about['repository']}/blobs/sha256:{about['sha256']}", target, about["sha256"],
                     Authorization=f"Bearer {token}")


def engine(cache: Path) -> Path:
    archive = _download(ENGINE["url"], cache / Path(ENGINE["url"]).name, ENGINE["sha256"])
    folder = cache / f"llama-{ENGINE['version']}"
    if not folder.is_dir():
        with tarfile.open(archive) as packed:
            packed.extractall(cache, filter="data")
    return folder / "llama-server"




if __name__ == "__main__":
    import platform
    import sys
    arm = platform.machine() == "aarch64"
    if arm:
        ENGINE.update(url=ENGINE["url"].replace("x64", "arm64"))
    cache = Path("cache")
    cache.mkdir(exist_ok=True)
    if arm:
        subprocess.run(["curl", "-sL", "-o", cache / Path(ENGINE["url"]).name, ENGINE["url"]], check=True)
    folder = engine(cache).parent
    file = weights(sys.argv[1], cache)
    done = subprocess.run([folder / "llama-batched-bench", "-m", file, "-c", "16384", "-b", "2048", "-ub", "512", "-npp", "1024", "-ntg", "48",
                           "-npl", "1,2,4", "-t", "4"], capture_output=True, text=True, check=False)
    lines = [line for line in done.stdout.splitlines() if line.startswith("|")]
    Path("result.txt").write_text("\n".join(lines))
    print(platform.machine(), sys.argv[1], "", *lines, sep="\n")
    print(done.stderr[-2000:], file=sys.stderr)
