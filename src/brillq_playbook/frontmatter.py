"""Read the YAML front matter of a SKILL.md file.

Only the part of YAML that skill front matter uses is accepted: one level of
``key: value`` pairs, plain and quoted scalars, block scalars (``|`` and ``>``)
and one nested mapping of strings (``metadata``). Anything else is reported as a
problem instead of being guessed, because clients read front matter with strict
parsers and a value one parser accepts can break another.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

KEY = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.-]*)\s*:(?:\s+(.*))?$")
NESTED = re.compile(r"^(\s+)([A-Za-z0-9_][A-Za-z0-9_.-]*)\s*:(?:\s+(.*))?$")
BLOCK = re.compile(r"^([|>])([+-]?)([1-9]?)\s*(#.*)?$")
INDICATORS = set("*&!%@`[]{},")
NOT_STRING = re.compile(r"^(?:[-+]?\d+(?:\.\d+)?|true|false|yes|no|on|off|null|~)$", re.I)


@dataclass
class Parsed:
    """Front matter values, the body, and what could not be read cleanly."""

    data: dict[str, object]
    body: str
    body_line: int
    problems: list[tuple[int, str]] = field(default_factory=list)
    notes: list[tuple[int, str]] = field(default_factory=list)
    lines: dict[str, int] = field(default_factory=dict)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _double(text: str) -> str:
    out, i = [], 0
    escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "/": "/", "0": "\0", "r": "\r", " ": " "}
    while i < len(text):
        char = text[i]
        if char == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt in escapes:
                out.append(escapes[nxt])
                i += 2
                continue
            for letter, width in (("x", 2), ("u", 4), ("U", 8)):
                digits = text[i + 2:i + 2 + width]
                if nxt == letter and len(digits) == width and all(c in "0123456789abcdefABCDEF" for c in digits):
                    out.append(chr(int(digits, 16)))
                    i += 2 + width
                    break
            else:
                raise ValueError(f"unknown escape \\{nxt}")
            continue
        out.append(char)
        i += 1
    return "".join(out)


def _quoted(first: str, rest: list[str], quote: str) -> tuple[str, int, str]:
    """Read a quoted scalar that may continue on following lines.

    Returns the value, the number of extra lines used, and any text after the closing quote.
    """
    pieces = [first[1:]]
    used = 0
    while True:
        joined = "\n".join(pieces)
        end = _closing(joined, quote)
        if end is not None:
            inner, after = joined[:end], joined[end + 1:]
            break
        if used >= len(rest):
            raise ValueError("the quoted value is not closed")
        pieces.append(rest[used])
        used += 1
    folded = _fold(inner)
    value = _double(folded) if quote == '"' else folded.replace("''", "'")
    return value, used, after.strip()


def _fold(inner: str) -> str:
    """Line folding inside quoted scalars: a line break becomes a space, an empty line a newline."""
    rows = inner.split("\n")
    if len(rows) == 1:
        return inner
    out, breaks = rows[0].rstrip(), 0
    for row in rows[1:]:
        row = row.strip()
        if not row:
            breaks += 1
            continue
        out += "\n" * breaks if breaks else " "
        out += row
        breaks = 0
    return out + "\n" * breaks


def _closing(text: str, quote: str) -> int | None:
    i = 0
    while i < len(text):
        if quote == '"' and text[i] == "\\":
            i += 2
            continue
        if text[i] == quote:
            if quote == "'" and i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            return i
        i += 1
    return None


def _block(header: re.Match[str], rest: list[str]) -> tuple[str, int]:
    style, chomp, explicit = header.group(1), header.group(2), header.group(3)
    used, collected = 0, []
    while used < len(rest):
        line = rest[used]
        if line.strip() and _indent(line) == 0:
            break
        collected.append(line)
        used += 1
    while collected and not collected[-1].strip():
        collected.pop()
        used -= 1
    if not collected:
        return "", used
    width = int(explicit) if explicit else min(_indent(x) for x in collected if x.strip())
    lines = [x[width:] if x.strip() else "" for x in collected]
    if style == "|":
        text = "\n".join(lines)
    else:
        text, previous_blank = "", True
        for line in lines:
            if not line:
                text += "\n"
                previous_blank = True
            elif line.startswith(" "):
                text += ("\n" if text and not text.endswith("\n") else "") + line
                previous_blank = False
            else:
                text += ("" if previous_blank else " ") + line
                previous_blank = False
    if chomp != "-":
        text += "\n"
    return text, used


def _plain(raw: str, number: int, notes: list[tuple[int, str]], problems: list[tuple[int, str]]) -> str:
    value = raw
    comment = re.search(r"\s#", value)
    if comment:
        notes.append((number, "the text after ' #' is a YAML comment and is dropped; quote the value to keep it"))
        value = value[: comment.start()]
    value = value.strip()
    if re.search(r":\s", value) or value.endswith(":"):
        problems.append((number, "an unquoted value contains ': ', which strict YAML parsers reject; quote the value"))
    if value and (value[0] in INDICATORS or value.startswith(("- ", "? ", "--- "))):
        problems.append((number, f"a value starting with {value[0]!r} must be quoted"))
    return value


def parse(text: str) -> Parsed:
    """Split SKILL.md text into front matter values and body."""
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return Parsed({}, text, 1, [(1, "SKILL.md must start with front matter between two --- lines")])
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        return Parsed({}, "", 1, [(1, "the front matter is not closed with a --- line")])
    result = Parsed({}, "\n".join(lines[end + 1:]), end + 2)
    block = lines[1:end]
    i = 0
    while i < len(block):
        number, line = i + 2, block[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if "\t" in line[: len(line) - len(line.lstrip())]:
            result.problems.append((number, "tabs are not allowed for indentation in YAML"))
            i += 1
            continue
        if _indent(line):
            result.problems.append((number, "unexpected indentation"))
            i += 1
            continue
        match = KEY.match(line.rstrip())
        if not match:
            result.problems.append((number, "expected 'key: value'"))
            i += 1
            continue
        key, raw = match.group(1), (match.group(2) or "").rstrip()
        if key in result.data:
            result.problems.append((number, f"duplicate key '{key}'"))
        result.lines[key] = number
        rest = block[i + 1:]
        used = 0
        try:
            if not raw or raw.startswith("#"):
                value, used = _nested(rest, i + 3, result)
            elif BLOCK.match(raw):
                value, used = _block(BLOCK.match(raw), rest)
            elif raw[0] in "\"'":
                value, used, after = _quoted(raw, rest, raw[0])
                if after and not after.startswith("#"):
                    result.problems.append((number, "unexpected text after the closing quote"))
            else:
                continuation = []
                while used < len(rest) and rest[used].strip() and _indent(rest[used]) > 0:
                    continuation.append(rest[used].strip())
                    used += 1
                value = _plain(" ".join([raw, *continuation]), number, result.notes, result.problems)
        except ValueError as error:
            result.problems.append((number, str(error)))
            value = ""
        result.data[key] = value
        i += 1 + used
    return result


def _nested(rest: list[str], first_number: int, result: Parsed) -> tuple[object, int]:
    """Read an indented mapping (or reject a list) under a key with no value."""
    used, mapping = 0, {}
    while used < len(rest):
        line = rest[used]
        if not line.strip() or line.strip().startswith("#"):
            used += 1
            continue
        if _indent(line) == 0:
            break
        number = first_number + used
        if line.strip().startswith("- "):
            result.problems.append((number, "lists are not used in skill front matter; write a string"))
            used += 1
            continue
        match = NESTED.match(line.rstrip())
        if not match:
            result.problems.append((number, "expected '  key: value' inside the mapping"))
            used += 1
            continue
        key, raw = match.group(2), (match.group(3) or "").strip()
        if raw[:1] in ("'", '"'):
            try:
                value, _, _ = _quoted(raw, [], raw[0])
            except ValueError as error:
                result.problems.append((number, str(error)))
                value = ""
        else:
            value = _plain(raw, number, result.notes, result.problems)
            if NOT_STRING.match(value):
                result.notes.append((number, f"most YAML parsers read {value!r} as a number or boolean; quote it to keep a string"))
        if key in mapping:
            result.problems.append((number, f"duplicate key '{key}'"))
        mapping[key] = value
        used += 1
    while used and not rest[used - 1].strip():
        used -= 1
    return (mapping if mapping else ""), used
