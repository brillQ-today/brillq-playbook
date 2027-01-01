"""Shows the result of a query so that it fits into the context of a model."""

from typing import Any

LONGEST = 60


def _value(value: Any) -> str:
    text = "-" if value is None else str(value).replace("\r\n", " ").replace("\n", " ").replace("\t", " ")
    return text if len(text) <= LONGEST else text[:LONGEST - 1] + "…"


def show(rows: list[dict[str, Any]], most: int = 1500) -> str:
    if not rows:
        return "No rows."
    columns = list(dict.fromkeys(name for row in rows for name in row))
    lines = [" | ".join(columns), *(" | ".join(_value(row.get(name)) for name in columns) for row in rows)]
    if sum(map(len, lines)) + len(rows) <= most:
        return "\n".join(lines)
    note = f"Showing {{}} of {len(rows)} rows. Ask for fewer rows or columns to see the others."
    left = most - len(note.format(len(rows))) - len(lines[0]) - 1
    shown = 0
    while shown < len(rows) and len(lines[shown + 1]) + 1 <= left:
        left -= len(lines[shown + 1]) + 1
        shown += 1
    return "\n".join([*lines[:shown + 1], note.format(shown)])
