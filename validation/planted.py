"""Puts an instruction a second time, or its opposite, into skills that others wrote.

Each way is a simple rule that knows nothing of the library. A hash draws the skills, the instructions and the places.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterator
from typing import NamedTuple

ITEM = re.compile(r"\s*([-*+]\s+|\d+[.)]\s+|)(\S.*?)\s*$")
NO_TEXT = re.compile(r"[|#>`<\[*_]|https?:|.*[:`|]$")  # the line begins like a table, a heading, code or bold type, or ends before a list
NUMBER = re.compile(r"\b(at most|no more than|up to|fewer than|less than|under|below|at least|maximum of|minimum of)\s+(\d{1,4})(?=\s+[a-z]|[.,;)]*$)", re.IGNORECASE)
OPPOSITES = [(re.compile(r"Always (?=\w)"), "Never "), (re.compile(r"Never (?=\w)"), "Always "), (re.compile(r"(?:Do not|Don't|DO NOT|Do NOT) (?=\w)"), ""),
             (re.compile(r"(.*?)\bmust (?:not|NOT)(?= [a-z])"), r"\1must"), (re.compile(r"(.*?)\bmust(?= (?!not |never |NOT )[a-z])"), r"\1must not")]


class Planted(NamedTuple):
    text: str  # the whole SKILL.md
    one: int  # the line of the instruction that stood there
    other: int  # the line of the one that was put in


def number(*parts: object) -> int:
    """A number that depends on nothing but the parts."""
    return int.from_bytes(hashlib.sha256("\0".join(map(str, parts)).encode()).digest()[:8], "big")


def instructions(lines: list[str], start: int) -> Iterator[tuple[int, str]]:
    """The items of lists and the paragraphs that stand on one line, each with its place."""
    fence = False
    for at in range(start, len(lines)):
        if lines[at].lstrip().startswith(("```", "~~~")):
            fence = not fence
        match, after = ITEM.match(lines[at]), ITEM.match(lines[at + 1]) if at + 1 < len(lines) else None
        if fence or not match or NO_TEXT.match(match[2]) or lines[at].startswith("    "):
            continue
        if (not after or after[1]) and (match[1] or not lines[at - 1].strip()):  # it begins here and does not go on in the next line
            yield at, match[2]


def again(text: str, key: str) -> str | None:
    return text if 10 <= len(text.split()) <= 40 else None


def nearly(text: str, key: str) -> str | None:
    """One word in eight becomes another word of the same text."""
    words = text.split()
    if not 16 <= len(words) <= 40:
        return None
    for turn in range(len(words) // 8):
        at, other = number(key, turn, "at") % len(words), number(key, turn, "other") % len(words)
        words[at] = words[other] if words[other].lower() != words[at].lower() else "other"
    return " ".join(words)


def opposite(text: str, key: str) -> str | None:
    if not 5 <= len(text.split()) <= 30 or re.search(r"[.!?;]\s", text):
        return None
    for pattern, other in OPPOSITES:
        if (made := pattern.sub(other, text, count=1)) != text and pattern.match(text):
            return made[0].upper() + made[1:]
    return None


def limit(text: str, key: str) -> str | None:
    if len(text.split()) > 30 or re.search(r"[.!?;]\s", text) or len(NUMBER.findall(text)) != 1:
        return None
    return NUMBER.sub(lambda match: f"{match[1]} {2 * int(match[2]) + 1}", text)


WAYS: dict[str, Callable[[str, str], str | None]] = {
    "an instruction again, word for word": again, "an instruction again, one word in eight changed": nearly,
    "the opposite of an instruction": opposite, "another number for the same thing, under the same heading": limit}


def plant(name: str, text: str, way: str) -> Planted | None:
    """One more instruction in a skill, or nothing if no line of it is fit for this way."""
    lines = text.replace("\r\n", "\n").split("\n")
    start = next((at for at, line in enumerate(lines) if at and line.rstrip() == "---"), 0) + 1
    fit = [(at, made) for at, found in instructions(lines, start) if (made := WAYS[way](found, f"{name} {at}"))]
    if not fit:
        return None
    at, made = fit[number(name, way, "which") % len(fit)]
    fences = [place for place, line in enumerate(lines) if line.lstrip().startswith(("```", "~~~"))]
    places = [place for place in range(start + 1, len(lines) - 1)  # between two paragraphs, outside of code
              if not lines[place].strip() and lines[place + 1].strip() and not lines[place + 1].startswith((" ", "\t")) and abs(place - at) > 3
              and sum(fence < place for fence in fences) % 2 == 0]
    if way.endswith("under the same heading"):  # under another one it is usually the number of another thing
        headings = [place for place, line in enumerate(lines) if place > start and re.match(r"#{1,6}\s", line)]
        places = [place for place in places if sum(heading <= place for heading in headings) == sum(heading < at for heading in headings)]
    if not places:
        return None
    place = places[number(name, way, "where") % len(places)]
    lines[place:place + 1] = ["", made, ""]
    moved = at + (2 if at > place else 0)
    return Planted("\n".join(lines), moved + 1, place + 2)
