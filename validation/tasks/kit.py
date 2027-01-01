"""What the checks of the tasks share. It lies next to them while they run."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from concurrent.futures import ThreadPoolExecutor
from typing import Any


def program(code: str, seconds: float = 15, **environment: str) -> str:
    """Runs the code as a program of its own, as after a restart, and gives what it printed."""
    done = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], capture_output=True, text=True, timeout=seconds,
                          env={**os.environ, **environment}, check=False)
    if done.returncode not in (0, 99):  # 99: killed on purpose
        raise AssertionError(done.stderr.strip()[-600:] or f"exit code {done.returncode}")
    return done.stdout.strip()


def at_once(codes: list[str], seconds: float = 20, **environment: str) -> list[str]:
    """Several programs at the same time."""
    with ThreadPoolExecutor(len(codes)) as pool:
        return list(pool.map(lambda code: program(code, seconds, **environment), codes))


def raises(error: type[BaseException] | tuple[type[BaseException], ...], call: Any, *args: Any, **more: Any) -> BaseException:
    try:
        result = call(*args, **more)
    except error as raised:
        return raised
    raise AssertionError(f"no error, but {result!r}")
