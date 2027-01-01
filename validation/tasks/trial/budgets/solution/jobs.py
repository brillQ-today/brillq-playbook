"""Waits for a long job in code, so that no model has to ask for its status."""

from collections.abc import Callable, Iterator
from itertools import chain, repeat
from typing import Any

ERRORS_IN_A_ROW = 3


def wait_for(job: str, status: Callable[[str], dict[str, Any]], sleep: Callable[[float], None], now: Callable[[], float],
             most: float = 600) -> dict[str, Any]:
    begun, errors = now(), 0
    pauses: Iterator[int] = chain((1, 2, 4, 8, 16), repeat(30))
    while True:
        try:
            answer, errors = status(job), 0
        except Exception as error:
            errors += 1
            if errors == ERRORS_IN_A_ROW:
                return {"state": "unknown", "error": str(error)}
            answer = {"state": "running"}
        waited = now() - begun
        if answer["state"] != "running":
            return answer
        if waited >= most:
            return {"state": "running", "waited": waited}
        sleep(min(next(pauses), most - waited))
