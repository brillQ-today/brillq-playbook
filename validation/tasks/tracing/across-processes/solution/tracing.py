"""Spans that belong together across threads and programs."""

import json
import os
import re
import secrets
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

HEADER = re.compile(r"(?P<version>[0-9a-f]{2})-(?P<trace>[0-9a-f]{32})-(?P<span>[0-9a-f]{16})-[0-9a-f]{2}(?P<more>-.*)?")
_current: ContextVar[tuple[str, str] | None] = ContextVar("current", default=None)  # the numbers of the trace and the span


def _number(size: int) -> str:
    while not int(number := secrets.token_hex(size), 16):
        pass
    return number


@contextmanager
def span(name: str) -> Iterator[None]:
    trace_id, parent_id = _current.get() or (_number(16), None)
    span_id = _number(8)
    token = _current.set((trace_id, span_id))
    start, error = time.time(), None
    try:
        yield
    except BaseException as raised:
        error = type(raised).__name__
        raise
    finally:
        _current.reset(token)
        line = json.dumps({"name": name, "trace_id": trace_id, "span_id": span_id, "parent_id": parent_id, "start": start, "end": time.time(), "error": error})
        with open(os.environ.get("SPANS", "spans.jsonl"), "a", encoding="utf-8") as file:
            file.write(line + "\n")


def headers() -> dict[str, str]:
    current = _current.get()
    return {"traceparent": f"00-{current[0]}-{current[1]}-01"} if current else {}


def _read(header: str | None) -> tuple[str, str] | None:
    """The trace and the span in a header, by the rules of the W3C."""
    found = HEADER.fullmatch(header or "")
    if not found or found["version"] == "ff" or (found["version"] == "00" and found["more"]):
        return None
    if not int(found["trace"], 16) or not int(found["span"], 16):
        return None
    return found["trace"], found["span"]


@contextmanager
def continued(header: str | None) -> Iterator[None]:
    token = _current.set(_read(header))
    try:
        yield
    finally:
        _current.reset(token)
