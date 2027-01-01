"""Puts graded runs with and without a set of instructions into one summary."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean
from typing import Any

SIDES = ("with_skill", "without_skill")


def summary(folder: str) -> dict[str, Any]:
    rates: dict[str, list[float]] = {side: [] for side in SIDES}
    tokens: dict[str, list[int]] = {side: [] for side in SIDES}
    outcomes: dict[str, dict[str, list[bool]]] = defaultdict(lambda: {side: [] for side in SIDES})
    unreadable = []
    for path in sorted(Path(folder).glob("eval-*/*/run-*/grading.json")):
        name, side = path.parts[-4].removeprefix("eval-"), path.parts[-3]
        try:
            results = [(each["text"], bool(each["passed"])) for each in json.loads(path.read_text(encoding="utf-8"))["assertion_results"]]
        except (ValueError, KeyError, TypeError):
            unreadable.append(path.relative_to(folder).as_posix())
            continue
        rates[side].append(fmean(passed for _, passed in results) if results else 0.0)
        for text, passed in results:
            outcomes[f"{name}: {text}"][side].append(passed)
        timing = path.with_name("timing.json")
        if timing.exists():
            tokens[side].append(json.loads(timing.read_text(encoding="utf-8"))["total_tokens"])
    mean = {side: fmean(rates[side]) if rates[side] else 0.0 for side in SIDES}
    both = {name: (with_it, without) for name, sides in outcomes.items() if (with_it := sides["with_skill"]) and (without := sides["without_skill"])}
    return {
        **{side: {"runs": len(rates[side]), "pass_rate": mean[side], "tokens": fmean(tokens[side]) if tokens[side] else None} for side in SIDES},
        "difference": mean["with_skill"] - mean["without_skill"],
        "helps": sorted(name for name, (with_it, without) in both.items() if all(with_it) and not any(without)),
        "says_nothing": sorted(name for name, (with_it, without) in both.items() if all(with_it) and all(without)),
        "unreadable": unreadable,
    }
