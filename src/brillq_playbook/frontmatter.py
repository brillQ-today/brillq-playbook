"""Read the YAML front matter of a SKILL.md file.

Only the part of YAML that skill front matter uses is accepted: one level of
``key: value`` pairs, plain and quoted scalars, block scalars (``|`` and ``>``)
and one nested mapping of strings (``metadata``). Lists, deeper mappings and
values in brackets are read past and reported once each, with the key that holds
them. Anything else is reported as a problem instead of being guessed, because
clients read front matter with strict parsers and a value one parser accepts can
break another.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from dataclasses import dataclass, field
from functools import cached_property

KEY = re.compile(  # "in double quotes", 'in single quotes' or plain; then the colon and the text after it
    r"""^(?:"((?:[^"\\]|\\.)*)"|'((?:[^']|'')*)'|((?:[^\s\-?:,\[\]{}#&*!|>'"%@`]|[-?:](?=\S))(?:(?!\s\#).)*?))(?<!\s)\s*:(?:\s+(.*))?$""")
ITEM = re.compile(r"-(?:\s+(.*))?$")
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
    nested: list[tuple[int, str]] = field(default_factory=list)  # the problems that are lists or mappings, not bad YAML

    @cached_property
    def _starts(self) -> list[tuple[int, str]]:
        return sorted((line, key) for key, line in self.lines.items())

    def owner(self, number: int) -> str | None:
        """The field that a line of the front matter belongs to."""
        at = bisect_left(self._starts, (number + 1, ""))
        return self._starts[at - 1][1] if at else None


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
    while (end := _closing(pieces[-1], quote)) is None:
        if len(pieces) > len(rest):
            raise ValueError("the quoted value is not closed")
        pieces.append(rest[len(pieces) - 1])
    inner, after = "\n".join([*pieces[:-1], pieces[-1][:end]]), pieces[-1][end + 1:]
    folded = _fold(inner, escapes=quote == '"')
    value = _double(folded) if quote == '"' else folded.replace("''", "'")
    return value, len(pieces) - 1, after.strip()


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
    if any(indent < width for indent in filled) or (not explicit and any(len(x) > width for x in collected[:leading])):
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
    if value and (value[0] in INDICATORS or re.match(r"[-?:](\s|$)", value)):
        result.problems.append((number, f"a value starting with {value[0]!r} must be quoted"))
    elif NOT_STRING.match(value):
        result.notes.append((number, f"most YAML parsers read {value!r} as a number, a date, a boolean or null; quote it to keep a text"))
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


def _content(rest: list[str]) -> int | None:
    """The index of the first line that is neither empty nor a comment."""
    return next((i for i, line in enumerate(rest) if _tab(line) or not _skipped(line)), None)


def _skipped(line: str) -> bool:
    return not line.strip() or line.strip().startswith("#")


def _tab(line: str) -> bool:
    return "\t" in line[: len(line) - len(line.lstrip())]


def _name(match: re.Match[str]) -> str:
    if match[1] is not None:
        return _double(match[1])
    return match[3] if match[2] is None else match[2].replace("''", "'")


def _nest(result: Parsed, number: int, message: str) -> None:
    result.problems.append((number, message))
    result.nested.append((number, message))


def _value(name: str, raw: str, rest: list[str], parent: int, number: int, result: Parsed, depth: int = 0) -> tuple[object, int]:
    """The value of the key ``name``, which is indented by ``parent`` and stands on line ``number``: the text
    after the key or the lines below it. Returns how many of the following lines belong to it, too."""
    used = 0
    if not raw or raw.startswith("#"):
        first = _content(rest)
        if first is None:
            return None, 0
        line = rest[first]
        if _tab(line):
            result.problems.append((number + first + 1, "tabs are not allowed for indentation in YAML"))
            return "", first + 1
        below, text = _indent(line), line.strip()
        if below < parent or (below == parent and not ITEM.match(text)):
            return None, 0
        if ITEM.match(text):
            return _list(name, rest, first, below, number, result)
        if KEY.match(text):
            return _mapping(name, rest, first, below, parent, number, result, depth)
        raw, used = text, first + 1
        rest, number = rest[used:], number + used
    value, more = _flow(name, raw, rest, parent, number, result) if raw[0] in "[{" else _scalar(raw, rest, parent, number, result)
    return value, used + more


def _list(name: str, rest: list[str], first: int, width: int, number: int, result: Parsed) -> tuple[list[str], int]:
    """Read past a list and report it once."""
    items: list[str] = []
    used = first
    for at, line in enumerate(rest[first:], first + 1):
        item = ITEM.match(line.strip()) if _indent(line) == width else None
        if item:
            items.append((item[1] or "").strip())
        elif not _skipped(line) and _indent(line) <= width:
            break
        if line.strip():
            used = at
    _report_list(name, items, number, result)
    return items, used


def _report_list(name: str, items: list[str], number: int, result: Parsed) -> None:
    plain = [re.sub(r"\s#.*", "", item).strip("\"' \t") for item in items[:3]]
    example = (" " if name == "allowed-tools" else ", ").join(plain)
    advice = "write 'key: value' lines below it" if name == "metadata" else (
        f'write one text, for example "{example}"' if example and len(example) <= 60 else "write one text")
    _nest(result, number, f"'{name}' is a list; {advice}")


def _flow(name: str, raw: str, rest: list[str], parent: int, number: int, result: Parsed) -> tuple[object, int]:
    """Read past a value in brackets, which may go on over several lines, and report it once."""
    depth, quote, items = 0, "", [""]
    for used, line in enumerate([raw, *rest]):
        if used and line.strip() and _indent(line) <= parent:
            break
        before = " "
        for at, char in enumerate(line):
            if quote:
                quote = "" if char == quote and not (quote == '"' and before == "\\") else quote
            elif char in "\"'" and before in " \t[{,:":
                quote = char
            elif char == "#" and before in " \t":
                break
            else:
                depth += (char in "[{") - (char in "]}")
            before = "" if quote and before == char == "\\" else char  # a pair of backslashes is one
            if depth and not (depth == 1 and char in "[{," and not quote):
                items[-1] += char
            elif depth:
                items.append("")
            else:
                if (after := line[at + 1:].strip()) and not after.startswith("#"):
                    result.problems.append((number, f"a value starting with {raw[0]!r} must be quoted"))
                    return raw, used
                if raw[0] == "[":
                    items = [item.strip() for item in items if item.strip()]
                    _report_list(name, items, number, result)
                    return items, used
                _nest(result, number, f"'{name}' is written in braces, which the official skills-ref tool rejects; write one 'key: value' on each line")
                return {}, used
        items[-1] += " "
    raise ValueError(f"a value starting with {raw[0]!r} must be quoted; the bracket is not closed")


def _mapping(name: str, rest: list[str], first: int, width: int, parent: int, number: int, result: Parsed,
             depth: int) -> tuple[dict[str, object], int]:
    """Read the ``key: value`` lines below a key. Below a key of such a mapping they are reported once."""
    into = result
    if depth > 20:  # nobody writes this; read past it
        return {}, next((at for at, line in enumerate(rest) if not _skipped(line) and _indent(line) <= parent), len(rest))
    if depth:
        _nest(result, number, f"'{name}' holds a mapping of its own; only one level of 'key: value' below a field is allowed")
        into = Parsed({}, "", 0)
    mapping: dict[str, object] = {}
    used = first
    while used < len(rest):
        line, here = rest[used], number + used + 1
        if _tab(line):
            into.problems.append((here, "tabs are not allowed for indentation in YAML"))
        if _tab(line) or _skipped(line):
            used += 1
            continue
        if _indent(line) <= parent:
            break
        used += 1
        match = KEY.match(line.strip())
        if _indent(line) != width:
            into.problems.append((here, "the keys of a mapping must be indented alike"))
            continue
        if not match:
            into.problems.append((here, f"expected 'key: value' below '{name}'"))
            continue
        try:
            key = _name(match)
            value, more = _value(key, (match[4] or "").strip(), rest[used:], width, here, into, depth + 1)
        except ValueError as error:
            into.problems.append((here, str(error)))
            key, value, more = line.strip(), "", 0
        if value is None:
            into.notes.append((here, f"'{key}' has no value, which YAML reads as null; write a text"))
        if key in mapping:
            into.problems.append((here, f"duplicate key '{key}'"))
        mapping[key] = "" if value is None else value
        used += more
    while used and not rest[used - 1].strip():
        used -= 1
    if depth:
        nested = set(into.nested)
        result.problems += [problem for problem in into.problems if problem not in nested]
    return mapping, used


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
        i += 1
        match = KEY.match(line.rstrip())
        if _tab(line):
            result.problems.append((number, "tabs are not allowed for indentation in YAML"))
        elif _skipped(line):
            continue
        elif _indent(line):
            result.problems.append((number, "unexpected indentation"))
        elif not match:
            result.problems.append((number, "expected 'key: value'"))
        else:
            value: object = ""
            key, used = line.strip(), 0
            try:
                key = _name(match)
                if key in result.data:
                    result.problems.append((number, f"duplicate key '{key}'"))
                result.lines[key] = number
                value, used = _value(key, (match[4] or "").strip(), block[i:], 0, number, result)
            except ValueError as error:
                result.problems.append((number, str(error)))
            result.data[key] = "" if value is None else value
            i += used
    return result
