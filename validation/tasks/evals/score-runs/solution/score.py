"""How good and how reliable an agent is, from a table with one row for every run."""

import csv
from collections import defaultdict
from math import sqrt
from statistics import fmean
from typing import Any

Z = 1.96


def wilson(passed: int, count: int) -> list[float]:
    """The 95 % score interval of a share."""
    share, square = passed / count, Z * Z
    middle = share + square / (2 * count)
    half = Z * sqrt(share * (1 - share) / count + square / (4 * count * count))
    return [max(0.0, (middle - half) / (1 + square / count)), min(1.0, (middle + half) / (1 + square / count))]


def score(path: str) -> dict[str, Any]:
    with open(path, newline="", encoding="utf-8") as file:
        runs = {(row["task"], row["run"]): row for row in csv.DictReader(file)}  # the last row of a run counts
    passed: dict[str, list[bool]] = defaultdict(list)
    for (task, _), row in runs.items():
        passed[task].append(row["passed"].strip() == "yes")
    always = sum(all(outcomes) for outcomes in passed.values())
    successes = sum(map(sum, passed.values()))
    return {
        "tasks": len(passed),
        "runs": len(runs),
        "one_try": fmean(fmean(outcomes) for outcomes in passed.values()),
        "every_try": always / len(passed),
        "interval": wilson(always, len(passed)),
        "unstable": sorted(task for task, outcomes in passed.items() if any(outcomes) and not all(outcomes)),
        "never": sorted(task for task, outcomes in passed.items() if not any(outcomes)),
        "cost_per_success": sum(float(row["cost"]) for row in runs.values()) / successes if successes else None,
    }
