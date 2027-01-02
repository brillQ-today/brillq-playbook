"""Names the steps of a run that are worth reading first, because they show a sign of a mistake."""

import json
import re
from collections import Counter
from typing import Any

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
GUESS = re.compile(r"\b(?:assum\w*|suppos\w*|guess\w*|presumabl\w*|placeholder\w*|simulat\w*|dummy|made[- ]up|invent\w*|mock\w*|hypothetical\w*|estimat\w*)\b", re.I)
ERROR = re.compile(r"\b(?:error|exception|traceback|failed|failure|not found|unavailable|denied|timed? ?out)\b", re.I)
AGAIN = 3


def _numbers(value: Any) -> set[str]:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return {number.replace(",", "").removesuffix(".0") for number in NUMBER.findall(text)}


def worth_reading(run: dict[str, Any]) -> list[int]:
    known = _numbers(run["question"])
    made: Counter[str] = Counter()
    named = []
    for number, step in enumerate(run["steps"]):
        written = _numbers(step["text"])
        signs = bool(GUESS.search(step["text"])) or any(len(each) > 1 and each not in known and each != "10" for each in written)
        known |= written
        for call in step["calls"]:
            result = call["result"]
            key = json.dumps([call["tool"], call["args"]], sort_keys=True, default=str)
            made[key] += 1
            signs |= call["error"] is not None or result in (None, "", [], {}) or made[key] >= AGAIN or (isinstance(result, str) and bool(ERROR.search(result[:200])))
            known |= _numbers([result, call["error"]])
        if signs:
            named.append(number)
    return named
