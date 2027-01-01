"""Lists the places in the log of a team of agents that are worth reading first."""

import json
import re
from collections import Counter
from decimal import Decimal
from typing import Any

NUMBER = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
TIMES = 3


def _numbers(text: str) -> dict[Decimal, str]:
    """The numbers in a text by their value, each in the form in which it stands there first."""
    found: dict[Decimal, str] = {}
    for form in NUMBER.findall(text):
        found.setdefault(Decimal(form.replace(",", "")), form)
    return found


def _small(value: Decimal) -> bool:
    return value <= 10 and value == value.to_integral_value()


def evidence(run: dict[str, Any], silent: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    known = set(_numbers(run["question"]))
    made: Counter[str] = Counter()
    findings = []
    for number, step in enumerate(run["steps"]):
        failed, empty, repeated = [], [], []
        for call in step["calls"]:
            tool = call["tool"]
            if call["error"] is not None:
                failed.append(f"{tool}: {call['error']}")
            elif call["result"] in (None, "", [], {}) and tool not in silent:
                empty.append(tool)
            key = json.dumps([tool, call["args"]], sort_keys=True)
            made[key] += 1
            if made[key] >= TIMES:
                repeated.append(tool)
        written = _numbers(step["text"])
        nowhere = [form for value, form in written.items() if value not in known and not _small(value)]
        known |= set(written)
        for call in step["calls"]:
            known |= set(_numbers(json.dumps([call["result"], call["error"]], ensure_ascii=False)))
        findings += [{"step": number, "agent": step["agent"], "kind": kind, "detail": detail}
                     for kind, details in (("failed call", failed), ("empty result", empty), ("repeated call", repeated), ("number from nowhere", nowhere))
                     for detail in details]
    return findings
