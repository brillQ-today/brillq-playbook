"""Is the new version of an agent better, or is it chance?"""

from math import sqrt
from statistics import fmean, stdev
from typing import Any

Runs = dict[str, list[bool]]


def _verdict(broken: list[str], interval: list[float] | None) -> str:
    if broken:
        return "blocked"
    if interval is None:
        return "too few tasks"
    if interval[0] > 0:
        return "better"
    return "worse" if interval[1] < 0 else "no clear difference"


def compare(old: Runs, new: Runs, must_pass: tuple[str, ...] = ()) -> dict[str, Any]:
    both = sorted(old.keys() & new.keys())
    change = {name: fmean(new[name]) - fmean(old[name]) for name in both}
    difference = fmean(change.values()) if change else 0.0
    interval = None
    if len(both) >= 2:
        half = 1.96 * stdev(change.values()) / sqrt(len(both))
        interval = [difference - half, difference + half]
    broken = sorted(name for name in must_pass if not new.get(name) or not all(new[name]))
    return {
        "improved": [name for name in both if change[name] > 0],
        "worse": [name for name in both if change[name] < 0],
        "same": [name for name in both if change[name] == 0],
        "left_out": sorted(old.keys() ^ new.keys()),
        "difference": difference,
        "interval": interval,
        "broken": broken,
        "verdict": _verdict(broken, interval),
    }
