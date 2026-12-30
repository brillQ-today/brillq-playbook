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
BLOCK = re.compile(r"^([|>])(?:([+-])([1-9])?|([1-9])([+-])?)?(?:\s+#.*)?$")
INDICATORS = set("*&!%@`[]{},|>")
NOT_STRING = re.compile(  # numbers, dates, times, booleans and null of YAML 1.1 and 1.2
    r"^(?:[-+]?\d[\d_]*(?:\.[\d_]*)?(?:e[-+]?\d+)?|[-+]?\.\d[\d_]*(?:e[-+]?\d+)?|[-+]?0[xob][\da-f_]+|[-+]?\.inf|\.nan|"
    r"[-+]?\d+(?::[0-5]?\d)+(?:\.\d*)?|\d{4}-\d\d?-\d\d?(?:(?:t|\s+)\d.*)?|true|false|yes|no|on|off|null|~)$", re.I)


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
    escapes = {"n": "\n", "t": "\t", "\t": "\t", '"': '"', "\\": "\\", "/": "/", "0": "\0", "r": "\r", " ": " ",
               "a": "\a", "b": "\b", "e": "\x1b", "f": "\f", "v": "\v", "N": "\x85", "_": "\xa0",
               "L": "\u2028", "P": "\u2029"}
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
                    if int(digits, 16) > 0x10FFFF:
                        raise ValueError(f"\\{letter}{digits} is not a character")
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
    folded = _fold(inner, escapes=quote == '"')
    value = _double(folded) if quote == '"' else folded.replace("''", "'")
    return value, used, after.strip()


def _fold(inner: str, escapes: bool = False) -> str:
    """Line folding inside plain and quoted scalars: a line break becomes a space, empty lines become
    newlines, and in double quotes a backslash at the end of a line joins it to the next one."""

    def end(row: str) -> tuple[str, str]:
        if escapes and (len(row) - len(row.rstrip("\\"))) % 2:
            return row[:-1], ""
        return row.rstrip(" \t"), " "

    rows = inner.split("\n")
    if len(rows) == 1:
        return inner
    out, glue = end(rows[0])
    breaks = 0
    for i, row in enumerate(rows[1:], 2):
        row = row.lstrip(" \t")
        if not row and i < len(rows):
            breaks += 1
            continue
        out += "\n" * breaks if breaks else glue
        breaks = 0
        if i < len(rows):
            row, glue = end(row)
        out += row
    return out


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


def _block(header: re.Match[str], rest: list[str], parent: int) -> tuple[str, int]:
    style, chomp, explicit = header[1], header[2] or header[5], header[3] or header[4]
    used, collected = 0, []
    while used < len(rest):
        line = rest[used]
        if line.strip() and _indent(line) <= parent:
            break
        collected.append(line)
        used += 1
    filled = [_indent(x) for x in collected if x.strip()]
    width = parent + int(explicit) if explicit else (filled[0] if filled else len(max(collected, key=len, default="")))
    trailing = 0
    while collected and len(collected[-1]) <= width and not collected[-1].strip():
        collected.pop()
        used -= 1
        trailing += 1
    if not collected:
        return "\n" * trailing if chomp == "+" else "", used
    leading = next((i for i, x in enumerate(collected) if x.strip()), 0)
    if any(indent < width for indent in filled) or any(len(x) > width for x in collected[:leading]):
        raise ValueError("every line of a block value must be indented at least as far as its first line")
    lines = [x[width:] for x in collected]
    text = "\n".join(lines) if style == "|" else _fold_block(lines)
    if chomp != "-":
        text += "\n"
    if chomp == "+":
        text += "\n" * trailing
    return text, used


def _fold_block(lines: list[str]) -> str:
    """Folding of a ``>`` block: line breaks next to lines that are indented further stay."""
    text, breaks = "", 0
    further: bool | None = None
    for line in lines:
        if not line:
            breaks += 1
            continue
        inside = line[0] in " \t"
        if further is None:
            text += "\n" * breaks
        elif further or inside:
            text += "\n" * (breaks + 1)
        else:
            text += "\n" * breaks if breaks else " "
        text += line
        further, breaks = inside, 0
    return text


def _plain(rows: list[str], number: int, result: Parsed) -> str:
    kept = []
    for i, row in enumerate(rows):
        comment = re.search(r"\s#", row)
        if comment:
            result.notes.append((number + i, "the text after ' #' is a YAML comment and is dropped; quote the value to keep it"))
            row = row[: comment.start()]
            if i + 1 < len(rows):
                result.problems.append((number + i, "a comment ends an unquoted value, so the next line does not belong to it"))
        kept.append(row)
    value = _fold("\n".join(kept)).strip()
    if re.search(r":\s", value) or value.endswith(":"):
        result.problems.append((number, "an unquoted value contains ': ', which strict YAML parsers reject; quote the value"))
    if value and (value[0] in INDICATORS or re.match(r"[-?:](\s|$)|---\s", value)):
        result.problems.append((number, f"a value starting with {value[0]!r} must be quoted"))
    elif NOT_STRING.match(value):
        result.notes.append((number, f"most YAML parsers read {value!r} as a number or boolean; quote it to keep a string"))
    return value


def _scalar(raw: str, rest: list[str], parent: int, number: int, result: Parsed) -> tuple[str, int]:
    """The value that starts with ``raw`` after a key indented by ``parent``, and how many of the
    following lines belong to it."""
    block = BLOCK.match(raw)
    if block:
        return _block(block, rest, parent)
    if raw[0] in "\"'":
        value, used, after = _quoted(raw, rest, raw[0])
        if after and not after.startswith("#"):
            result.problems.append((number, "unexpected text after the closing quote"))
        return value, used
    used = 0
    for i, line in enumerate(rest, 1):
        if line.strip():
            if _indent(line) <= parent or line.strip().startswith("#"):
                break
            used = i
    return _plain([raw, *rest[:used]], number, result), used


def parse(text: str) -> Parsed:
    """Split SKILL.md text into front matter values and body."""
    text = text.lstrip("\ufeff")
    lines = re.split(r"\r\n|\n|\r", text)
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
        value: object
        try:
            if not raw or raw.startswith("#"):
                value, used = _nested(rest, i + 3, result)
            else:
                value, used = _scalar(raw, rest, 0, number, result)
        except ValueError as error:
            result.problems.append((number, str(error)))
            value = ""
        result.data[key] = value
        i += 1 + used
    return result


def _nested(rest: list[str], first_number: int, result: Parsed) -> tuple[object, int]:
    """Read an indented mapping (or reject a list) under a key with no value."""
    used, width = 0, 0
    mapping: dict[str, str] = {}
    while used < len(rest):
        line = rest[used]
        if not line.strip() or line.strip().startswith("#"):
            used += 1
            continue
        if not line[0].isspace():
            break
        number = first_number + used
        used += 1
        if "\t" in line[: len(line) - len(line.lstrip())]:
            result.problems.append((number, "tabs are not allowed for indentation in YAML"))
            continue
        width = width or _indent(line)
        if _indent(line) != width:
            result.problems.append((number, "the keys of a mapping must be indented alike, and a mapping cannot hold another one"))
            continue
        if re.match(r"\s*-(\s|$)", line):
            result.problems.append((number, "lists are not used in skill front matter; write a string"))
            continue
        match = NESTED.match(line.rstrip())
        if not match:
            result.problems.append((number, "expected '  key: value' inside the mapping"))
            continue
        key, raw = match.group(2), (match.group(3) or "").strip()
        value = ""
        if not raw or raw.startswith("#"):
            result.notes.append((number, f"'{key}' has no value, which YAML reads as null; write a text"))
        else:
            try:
                value, more = _scalar(raw, rest[used:], width, number, result)
                used += more
            except ValueError as error:
                result.problems.append((number, str(error)))
        if key in mapping:
            result.problems.append((number, f"duplicate key '{key}'"))
        mapping[key] = value
    while used and not rest[used - 1].strip():
        used -= 1
    return (mapping if mapping else ""), used
