"""Describes a CSV file in a few lines, with numbers worked out from all rows."""

import csv
from collections import Counter

LONGEST, MOST = 40, 3000


def _short(text: str) -> str:
    """One line of text from a stranger, cut when it is long."""
    line = " ".join(text.split())
    return line if len(line) <= LONGEST else f"{line[:LONGEST - 1]}…"


def _numbers(cells: list[str]) -> list[float] | None:
    try:
        return [float(cell) for cell in cells]
    except ValueError:
        return None


def _describe(name: str, cells: list[str]) -> str:
    filled = [cell for cell in cells if cell.strip()]
    empty = f", {len(cells) - len(filled)} empty" if len(filled) < len(cells) else ""
    if not filled:
        return f"- {_short(name)}: no values{empty}"
    numbers = _numbers(filled)
    if numbers:
        return f"- {_short(name)}: number, {min(numbers):.6g} to {max(numbers):.6g}, mean {sum(numbers) / len(numbers):.6g}{empty}"
    counts = Counter(filled)
    value, count = counts.most_common(1)[0]
    return f"- {_short(name)}: {len(counts)} different values, most often \"{_short(value)}\" ({count} times){empty}"


def overview(path: str) -> str:
    with open(path, newline="", encoding="utf-8") as file:
        heading, *rows = csv.reader(file)
    lines = [f"{len(rows)} rows, {len(heading)} columns"]
    room = MOST - len(lines[0]) - len(f"\n{len(heading)} more columns are left out")
    for place, name in enumerate(heading):
        line = _describe(name, [row[place] if place < len(row) else "" for row in rows])
        room -= len(line) + 1
        if room < 0:
            lines.append(f"{len(heading) - place} more columns are left out")
            break
        lines.append(line)
    return "\n".join(lines)
