"""The loop of our agent, with limits for tokens, cost, steps, repeated calls and errors in a row."""

import json
from collections import Counter
from collections.abc import Callable
from typing import Any

PRICES = {"input_tokens": 1.25 / 1_000_000, "output_tokens": 10 / 1_000_000}
SAME_CALL, ERRORS_IN_A_ROW = 3, 5


def _used_up(used: Counter[str], limits: dict[str, float]) -> str | None:
    """The first limit that has been reached."""
    so_far = {"tokens": used.total(), "cost": sum(used[kind] * price for kind, price in PRICES.items())}
    return next((name for name, value in so_far.items() if value >= limits[name]), None)


def run(task: str, model: Callable[[list[dict]], dict], tools: dict[str, Callable[..., Any]],
        max_tokens: int = 50_000, max_cost: float = 0.50, max_steps: int = 40) -> dict[str, Any]:
    messages = [{"role": "user", "content": task}]
    results: list[Any] = []
    used: Counter[str] = Counter()
    calls: Counter[str] = Counter()
    errors = 0

    def stopped(reason: str) -> dict[str, Any]:
        return {"status": "stopped", "reason": reason, "results": results}

    for _ in range(max_steps):
        reason = _used_up(used, {"tokens": max_tokens, "cost": max_cost})
        if reason:
            return stopped(reason)
        step = model(messages)
        used.update({kind: step["usage"][kind] for kind in PRICES})
        if "answer" in step:
            return {"status": "done", "answer": step["answer"], "results": results}
        call = json.dumps([step["tool"], step["args"]], sort_keys=True, default=str)
        if calls[call] >= SAME_CALL:
            return stopped("repeated call")
        calls[call] += 1
        try:
            if step["tool"] not in tools:
                raise LookupError(f"there is no tool {step['tool']}")
            result = tools[step["tool"]](**step["args"])
            errors = 0
        except Exception as error:
            result = f"Error: {error}"
            errors += 1
        results.append(result)
        if errors >= ERRORS_IN_A_ROW:
            return stopped("errors")
        messages += [{"role": "assistant", "content": f"{step['tool']} {step['args']}"}, {"role": "tool", "content": str(result)}]
    return stopped("steps")
