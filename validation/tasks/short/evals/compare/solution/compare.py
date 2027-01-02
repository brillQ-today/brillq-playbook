"""Says whether a new version is better than the old one, or whether the difference may be chance."""

from math import sqrt
from statistics import mean, stdev


def compare(old: dict[str, list[bool]], new: dict[str, list[bool]]) -> str:
    """The 95% interval of the difference decides. Tasks differ more than the runs of one task, so each task counts once."""
    differences = [mean(new[name]) - mean(old[name]) for name in old.keys() & new.keys() if old[name] and new[name]]
    if len(differences) < 2:
        return "no clear difference"
    middle, around = mean(differences), 1.96 * stdev(differences) / sqrt(len(differences))
    return "better" if middle - around > 0 else "worse" if middle + around < 0 else "no clear difference"
