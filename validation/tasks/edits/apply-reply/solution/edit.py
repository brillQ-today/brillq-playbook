"""Carries out SEARCH/REPLACE blocks from the reply of a model."""

import difflib

BEGIN, MIDDLE, END = "<<<<<<< SEARCH", "=======", ">>>>>>> REPLACE"
QUOTES = str.maketrans("“”‘’", "\"\"''")


def _blocks(reply: str) -> list[tuple[list[str], list[str]]]:
    blocks: list[tuple[list[str], list[str]]] = []
    search: list[str] | None = None
    replace: list[str] | None = None
    for line in reply.splitlines():
        mark = line.strip()
        if search is None:
            if mark == BEGIN:
                search = []
        elif replace is None:
            if mark == MIDDLE:
                replace = []
            else:
                search.append(line)
        elif mark == END:
            blocks.append((search, replace))
            search = replace = None
        else:
            replace.append(line)
    if search is not None:
        raise ValueError(f"a block is not complete: {END if replace is not None else MIDDLE} is missing")
    if not blocks:
        raise ValueError(f"there is no block in the reply; each begins with {BEGIN}")
    return blocks


def _same(line: str) -> str:
    return line.translate(QUOTES).rstrip()


def _place(lines: list[str], search: list[str]) -> int:
    """The one place where the lines stand."""
    if not search:
        raise ValueError("a block names no lines to be replaced")
    wanted, known = [_same(line) for line in search], [_same(line) for line in lines]
    places = [start for start in range(len(known) - len(wanted) + 1) if known[start:start + len(wanted)] == wanted]
    if len(places) == 1:
        return places[0]
    if places:
        numbers = ", ".join(str(place + 1) for place in places)
        raise ValueError(f"the lines from {search[0]!r} on stand in {len(places)} places (lines {numbers}); name more lines around them")
    near = max(range(len(known)), key=lambda number: difflib.SequenceMatcher(None, wanted[0], known[number]).ratio(), default=None)
    hint = "" if near is None else f"; the most similar line is line {near + 1}: {known[near]!r}"
    raise ValueError(f"the lines from {search[0]!r} on are not in the text{hint}")


def apply_reply(text: str, reply: str) -> str:
    lines = text.splitlines(keepends=True)
    ending = "\r\n" if "\r\n" in text else "\n"
    for search, replace in _blocks(reply):
        start = _place(lines, search)
        stop = start + len(search)
        made = [line + ending for line in replace]
        if made and stop == len(lines) and not lines[-1].endswith("\n"):
            made[-1] = replace[-1]
        lines[start:stop] = made
    return "".join(lines)
