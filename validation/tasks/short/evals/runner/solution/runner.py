"""Tests an agent: every task several times, each run in a folder of its own."""

import os
import signal
import subprocess
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

AT_ONCE = 4


def _run(agent: list[str], prompt: str, folder: str, seconds: float) -> str:
    """Why the program failed, or nothing."""
    process = subprocess.Popen(agent, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               text=True, start_new_session=True)
    try:
        process.communicate(prompt, timeout=seconds)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)  # the program and all that it has started
        process.wait()
        return "too slow"
    return f"exit code {process.returncode}" if process.returncode else ""


def _check(check: Callable[[str], bool], folder: str) -> str:
    try:
        return "" if check(folder) is True else "check failed"
    except Exception as error:
        return f"check raised {type(error).__name__}: {error}"


def _once(agent: list[str], task: dict[str, Any], seconds: float) -> bool:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for name, text in task["files"].items():
            path = Path(folder, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        try:
            why = _run(agent, task["prompt"], folder, seconds) or _check(task["check"], folder)
        except OSError as error:
            why = f"the agent did not start: {error}"
    if why:
        print(f"{task['name']}: {why}", file=sys.stderr)
    return not why


def evaluate(agent: list[str], tasks: list[dict[str, Any]], k: int = 3, seconds: float = 60) -> dict[str, list[bool]]:
    with ThreadPoolExecutor(AT_ONCE) as pool:
        runs = list(pool.map(lambda task: _once(agent, task, seconds), [task for task in tasks for _ in range(k)]))
    return {task["name"]: runs[place * k:(place + 1) * k] for place, task in enumerate(tasks)}
