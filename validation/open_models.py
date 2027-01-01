"""Open models on this machine: a file with the weights from Docker Hub and an engine from its release on GitHub,
both checked against their hashes, and a local server that answers questions. Needs Linux on x86-64 or ARM and no account.

The weights are compressed to about four bits each, which is how these models are usually run on ordinary computers.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import platform
import re
import shlex
import subprocess
import tarfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ENGINE = {"name": "llama.cpp", "version": "b13876", "licence": "MIT", "url": "https://github.com/ggml-org/llama.cpp/releases/download/b13876/",
          "x86_64": ("llama-b13876-bin-ubuntu-x64.tar.gz", "c6d9e1fc078b2e0de8321f014c93356b2495ccc4522482e255e5f45b161c4fe5"),
          "aarch64": ("llama-b13876-bin-ubuntu-arm64.tar.gz", "064492b8eaf99e693dbd593ba5274e0969474e708c24edee91c2121a8ccb31cb")}
NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}
MODELS: dict[str, dict[str, Any]] = {
    "gemma-4-e4b": {
        "name": "Gemma 4 E4B", "maker": "Google", "licence": "Apache-2.0", "repository": "ai/gemma4", "options": NO_THINKING,
        "sha256": "85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87", "gigabytes": 4.98},
    "gpt-oss-20b": {
        "name": "gpt-oss 20B", "maker": "OpenAI", "licence": "Apache-2.0", "repository": "ai/gpt-oss", "options": {"reasoning_effort": "low"}, "channels": True,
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


def said(raw: str) -> str:
    """What gpt-oss says. It thinks in a channel of its own, and now and then it calls a shell or Python, which it knows
    from its training. The server leaves such calls out of its answer. Here they count as the commands that they are."""
    parts = []
    for message in raw.split("<|start|>assistant"):
        head, _, text = message.partition("<|message|>")
        text = re.split(r"<\|(?:end|call|return)\|>", text)[0]
        tool = re.search(r"to=([\w.]+)", head)
        if tool:
            parts.append(_command(tool[1], text))
        elif "analysis" not in head:
            parts.append(text)
    return "\n\n".join(parts).strip()


def _command(tool: str, text: str) -> str:
    """A call as a block that an agent of ``agents.py`` could have written."""
    try:
        called = json.loads(text)
    except ValueError:
        called = text
    if isinstance(called, dict):
        called = next((called[key] for key in ("cmd", "command", "code", "script") if called.get(key)), text)
    if isinstance(called, list):
        words = [str(word) for word in called]
        called = words[-1] if len(words) == 3 and words[0].rpartition("/")[2] in ("bash", "sh") and words[1].startswith("-") else shlex.join(words)
    if not re.search("exec|shell|bash|terminal|python", tool):
        return f"(a call of the tool {tool}: {text})"
    if "python" in tool:
        called = f"python - <<'END_OF_PROGRAM'\n{called}\nEND_OF_PROGRAM"
    fence = "`````" if "```" in str(called) else "```"
    return f"{fence}bash\n{called}\n{fence}"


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
    name, sha256 = ENGINE[platform.machine()]
    archive = _download(f"{ENGINE['url']}{name}", cache / name, sha256)
    folder = cache / f"llama-{ENGINE['version']}"
    if not folder.is_dir():
        with tarfile.open(archive) as packed:
            packed.extractall(cache, filter="data")
    return folder / "llama-server"


class Server:
    """One model that answers on this machine. It answers ``slots`` questions at a time, which share a memory of
    ``context`` tokens."""

    def __init__(self, model: str, port: int, slots: int, context: int) -> None:
        self.model, self.address, self.slots, self.context = model, f"http://127.0.0.1:{port}", slots, context
        self._free, self._changed = context, threading.Condition()

    def ready(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.address}/health", timeout=10) as answer:
                return bool(answer.status == 200)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            return False

    def _post(self, path: str, request: dict[str, Any]) -> Any:
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    f"{self.address}{path}", json.dumps(request).encode(), {"Content-Type": "application/json"}), timeout=7200) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{self.model} gave no answer: {error.read().decode(errors='replace')[:300]}") from error

    @contextlib.contextmanager
    def _room(self, tokens: int) -> Iterator[None]:
        """Waits until so many tokens of the memory are free: questions asked at the same time must not fill it."""
        tokens = min(tokens, self.context)
        with self._changed:
            self._changed.wait_for(lambda: self._free >= tokens)
            self._free -= tokens
        try:
            yield
        finally:
            with self._changed:
                self._free += tokens
                self._changed.notify_all()

    def ask(self, messages: list[dict[str, str]], limit: int, slot: int = -1, seed: int = 0, temperature: float = 0.0) -> dict[str, Any]:
        """The reply, the tokens read and written, and the seconds. ``read_again`` counts those tokens of the ones read
        that a slot still had in its memory, because the text begins like the one before."""
        options = MODELS[self.model]["options"]
        how = {"temperature": temperature, "seed": seed, "cache_prompt": True, "id_slot": slot}
        size = sum(len(self._post("/tokenize", {"content": message["content"]})["tokens"]) + 50 for message in messages)
        with self._room(size + limit):
            began = time.monotonic()
            if MODELS[self.model].get("channels"):
                prompt = self._post("/apply-template", {"messages": messages, **options})["prompt"]
                reply = self._post("/completion", {"prompt": prompt, "n_predict": limit, "return_tokens": True, **how})
                text = said(self._post("/detokenize", {"tokens": reply["tokens"]})["content"])
                return {"text": text, "complete": reply["stop_type"] != "limit", "read": reply["tokens_evaluated"],
                        "read_again": reply["timings"].get("cache_n", 0), "written": reply["tokens_predicted"],
                        "seconds": round(time.monotonic() - began, 1)}
            reply = self._post("/v1/chat/completions", {"messages": messages, "max_tokens": limit, **how, **options})
        choice, usage = reply["choices"][0], reply["usage"]
        return {"text": choice["message"].get("content") or "", "complete": choice["finish_reason"] == "stop",
                "read": usage["prompt_tokens"], "read_again": reply["timings"].get("cache_n", 0), "written": usage["completion_tokens"],
                "seconds": round(time.monotonic() - began, 1)}


@contextlib.contextmanager
def serving(model: str, cache: Path, slots: int = 4, context: int = 49152, threads: int = 4, port: int = 8123) -> Iterator[Server]:
    """The model behind a local server, for as long as the block runs."""
    command = [str(engine(cache)), "-m", str(weights(model, cache)), "--port", str(port), "--threads", str(threads), "--parallel", str(slots),
               "--ctx-size", str(context), "--kv-unified", "--cache-ram", "0", "--jinja", "--no-webui"]
    with open(cache / f"{model}.log", "w", encoding="utf-8") as log, subprocess.Popen(command, stdout=log, stderr=log) as process:
        try:
            server = Server(model, port, slots, context)
            while not server.ready():
                if process.poll() is not None:
                    raise RuntimeError(f"the server stopped; see {log.name}")
                time.sleep(0.5)
            yield server
        finally:
            process.terminate()
