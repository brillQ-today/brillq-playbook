"""Read the YAML front matter of a SKILL.md file.

Only the part of YAML that skill front matter uses is accepted: one level of
``key: value`` pairs, plain and quoted scalars, block scalars (``|`` and ``>``)
and one nested mapping of strings (``metadata``), on lines of its own or in
braces. Lists and deeper mappings are read past and reported once each, with the
key that holds them. Anything else is reported as a problem instead of being
guessed, because clients read front matter with strict parsers and a value one
parser accepts can break another.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from dataclasses import dataclass, field
from functools import cached_property

KEY = re.compile(  # "in double quotes", 'in single quotes' or plain; then the colon and the text after it
    r"""^(?:"((?:[^"\\]|\\.)*)"|'((?:[^']|'')*)'|((?:[^\s\-?:,\[\]{}#&*!|>'"%@`]|[-?:](?=\S))(?:(?!\s\#).)*?))(?<!\s)(\s*:(?:\s+|$))(.*)$""")
ITEM = re.compile(r"-(?:\s+(.*))?$")
BLOCK = re.compile(r"^([|>])(?:([+-])([1-9])?|([1-9])([+-])?)?\s*(?:(?<=\s)#.*)?$")
INDICATORS = set("*&!%@`[]{},|>")
NOT_STRING = re.compile(  # numbers, dates, times, booleans and null of YAML 1.1 and 1.2
    r"^(?:[-+]?\d[\d_]*(?:\.[\d_]*)?(?:e[-+]?\d+)?|[-+]?\.\d[\d_]*(?:e[-+]?\d+)?|[-+]?0[xob][\da-f_]+|[-+]?\.inf|\.nan|"
    r"[-+]?\d+(?::[0-5]?\d)+(?:\.\d*)?|\d{4}-\d\d?-\d\d?(?:(?:t|\s+)\d.*)?|true|false|yes|no|on|off|null|~)$", re.I)
TAB = "a tab outside of quotes, which many YAML parsers refuse; write spaces"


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
    remarks: list[tuple[int, str]] = field(default_factory=list)  # right, and still not read by every tool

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

    Returns the value, the number of extra lines used, and the rest of the line after the closing quote.
    """
    pieces = [first[1:]]
    while (end := _closing(pieces[-1], quote)) is None:
        if len(pieces) > len(rest):
            raise ValueError("the quoted value is not closed")
        pieces.append(rest[len(pieces) - 1])
    inner, after = "\n".join([*pieces[:-1], pieces[-1][:end]]), pieces[-1][end + 1:]
    folded = _fold(inner, escapes=quote == '"')
    value = _double(folded) if quote == '"' else folded.replace("''", "'")
    return value, len(pieces) - 1, after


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


def _closing(text: str, quote: str, i: int = 0) -> int | None:
    """The place of the closing quote, looked for from place ``i`` on."""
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
    filled: list[int] = []  # how far the lines with text are indented
    while used < len(rest):
        line = rest[used]
        if line.strip():
            indent = _indent(line)
            if indent <= parent or (line[indent] == "#" and (filled or explicit) and indent < (parent + int(explicit) if explicit else filled[0])):
                break  # the next key, or a comment that no longer belongs to the text
            filled.append(indent)
        collected.append(line)
        used += 1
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
        if "\t" in (row[: comment.end()] if comment else row):
            result.problems.append((number + i, TAB))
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
    else:
        _not_text(value, number, result)
    return value


def _scalar(raw: str, rest: list[str], parent: int, number: int, result: Parsed) -> tuple[str, int]:
    """The value that starts with ``raw`` after a key indented by ``parent``, and how many of the
    following lines belong to it."""
    block = BLOCK.match(raw)
    if block:
        _after(raw.lstrip("|>+-123456789"), number, "", result)
        return _block(block, rest, parent)
    if raw[0] in "\"'":
        value, used, after = _quoted(raw, rest, raw[0])
        _after(after, number + used, "unexpected text after the closing quote", result)
        return value, used
    used = 0
    for i, line in enumerate(rest, 1):
        if line.strip():
            if _indent(line) <= parent or line.strip().startswith("#"):
                break
            used = i
    return _plain([raw, *rest[:used]], number, result), used


def _after(text: str, number: int, message: str, result: Parsed) -> bool:
    """Whether only spaces and a comment stand behind a value, as they have to; otherwise it is reported."""
    before = text.partition("#")[0]
    if before.strip():
        result.problems.append((number, message))
    elif "\t" in before:
        result.problems.append((number, TAB))
    return not before.strip()


def _content(rest: list[str]) -> int | None:
    """The index of the first line that is neither empty nor a comment."""
    return next((i for i, line in enumerate(rest) if _tab(line) or not _skipped(line)), None)


def _skipped(line: str) -> bool:
    return not line.strip() or line.strip().startswith("#")


def _tab(line: str) -> bool:
    return "\t" in line[: len(line) - len(line.lstrip())]


def _name(match: re.Match[str], number: int, result: Parsed) -> str:
    if "\t" in (match[3] or "") + match[4]:
        result.problems.append((number, TAB))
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
        below, text = _indent(line), line.lstrip()
        if below < parent or (below == parent and not ITEM.match(text)):
            return None, 0
        if ITEM.match(text):
            return _list(name, rest, first, below, number, result)
        if KEY.match(text):
            return _mapping(name, rest, first, below, parent, number, result, depth)
        raw, used = text, first + 1
        rest, number = rest[used:], number + used
    value, more = _flow(name, raw, rest, parent, number, result, depth) if raw[0] in "[{" else _scalar(raw, rest, parent, number, result)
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


class _Brackets:
    """A value in braces or brackets, which may go on over several lines, read the way YAML parsers read it."""

    def __init__(self, rows: list[str], parent: int, number: int, result: Parsed) -> None:
        self.text, self.at, self.parent, self.number, self.result = "\n".join(rows), 0, parent, number, result
        self.plain = False  # whether the value read last stands without quotes
        self.loose = 0  # the first line that is not indented

    def line(self) -> int:
        return self.number + self.text.count("\n", 0, self.at)

    def skip(self) -> str:
        """The next character that counts, behind spaces, line breaks and comments."""
        while self.at < len(self.text):
            char = self.text[self.at]
            if char == "#":
                end = self.text.find("\n", self.at)
                self.at = len(self.text) if end < 0 else end
            elif char in " \n":
                self.at += 1
            elif char == "\t":
                raise ValueError(TAB)
            else:
                start = self.text.rfind("\n", 0, self.at) + 1
                if start and char not in "}]" and not self.text[start:self.at].strip(" ") and self.at - start <= self.parent:
                    self.loose = self.loose or self.line()
                return char
        raise ValueError("the bracket is not closed")

    def node(self, depth: int) -> object:
        char = self.skip()
        self.plain = False
        if depth > 20:  # nobody writes this
            raise ValueError("the brackets are nested too deeply")
        if char == "{":
            return self.pairs(depth)
        if char == "[":
            return self.items(depth)
        if char in "\"'":
            end = _closing(self.text, char, self.at + 1)
            if end is None:
                raise ValueError("the quoted value is not closed")
            inner = _fold(self.text[self.at + 1:end], escapes=char == '"')
            self.at = end + 1
            return _double(inner) if char == '"' else inner.replace("''", "'")
        return self.unquoted()

    def unquoted(self) -> str:
        start, self.plain = self.at, True
        while self.at < len(self.text):
            char, after = self.text[self.at], self.text[self.at + 1:self.at + 2]
            if char in ",[]{}" or (char == ":" and after in " \t\n,[]{}") or (char == "#" and self.text[self.at - 1] in " \n"):
                break
            if char == "\t":
                raise ValueError(TAB)
            self.at += 1
        value = _fold(self.text[start:self.at].strip())
        if not value or value[0] in INDICATORS or value[0] in "?:" or re.match(r"-(\s|$)", value):
            raise ValueError(f"inside of it a value starts with {self.text[start]!r}")
        if "?" in value:
            raise ValueError("inside of it '?' must be quoted")
        return value

    def comma(self, closing: str) -> None:
        char = self.skip()
        if char == ",":
            self.at += 1
        elif char != closing:
            raise ValueError(f"inside of it a comma is missing before {char!r}")

    def pairs(self, depth: int) -> dict[str, object]:
        found: dict[str, object] = {}
        self.at += 1
        while self.skip() != "}":
            number, key, value = self.line(), self.node(depth + 1), None
            if not isinstance(key, str):
                raise ValueError("the key of a mapping must be text")
            if self.skip() == ":":
                if self.line() != number:
                    raise ValueError(f"the key {key!r} and its colon must stand on one line")
                self.at += 1
                value = None if self.skip() in ",}" else self.node(depth + 1)
            if key in found:
                self.result.problems.append((number, f"duplicate key '{key}'"))
            if depth:
                pass  # the mapping that holds this one is reported as a whole
            elif value is None:
                _null(key, number, self.result)
            elif isinstance(value, str) and self.plain:
                _not_text(value, number, self.result)
            else:
                _report(key, value, number, self.result)
            found[key] = "" if value is None else value
            self.comma("}")
        self.at += 1
        return found

    def items(self, depth: int) -> list[object]:
        found: list[object] = []
        self.at += 1
        while self.skip() != "]":
            value = self.node(depth + 1)
            if self.skip() == ":":  # a pair without braces
                self.at += 1
                value = {str(value): "" if self.skip() in ",]" else self.node(depth + 1)}
            found.append(value)
            self.comma("]")
        self.at += 1
        return found


def _report(name: str, value: object, number: int, result: Parsed) -> None:
    """A list or a mapping where a text belongs."""
    if isinstance(value, list):
        _report_list(name, [item for item in value if isinstance(item, str)], number, result)
    elif isinstance(value, dict):
        _nest(result, number, f"'{name}' holds a mapping of its own; only one level of 'key: value' below a field is allowed")


def _null(key: str, number: int, result: Parsed) -> None:
    result.notes.append((number, f"'{key}' has no value, which YAML reads as null; write a text"))


def _not_text(value: str, number: int, result: Parsed) -> None:
    if NOT_STRING.match(value):
        result.notes.append((number, f"most YAML parsers read {value!r} as a number, a date, a boolean or null; quote it to keep a text"))


def _flow(name: str, raw: str, rest: list[str], parent: int, number: int, result: Parsed, depth: int) -> tuple[object, int]:
    """Read a value in braces or brackets and report what is not one level of texts."""
    into = Parsed({}, "", 0)
    reader = _Brackets([raw, *rest], parent, number, into)
    try:
        value = reader.node(0)
    except ValueError as error:
        kind, at, reason = "braces" if raw[0] == "{" else "brackets", min(reader.line(), number + len(rest)), str(error)
        below = next((i for i, line in enumerate(rest) if line.strip() and _indent(line) <= parent and line.strip()[0] not in "}]"), len(rest))
        if at > number + below:  # it went on into the next key
            at, reason = number, "the bracket is not closed"
        where = f" in line {at}" if at != number else ""
        result.problems.append((number, f"the value in {kind} cannot be read, {reason}{where}; quote the value if it is a text"))
        return "", below
    used = reader.text.count("\n", 0, reader.at)
    if not _after(reader.text[reader.at:].partition("\n")[0], number + used, f"a value starting with {raw[0]!r} must be quoted", result):
        return raw, used
    nested = set(into.nested) if depth or isinstance(value, list) else set()  # the whole value is reported then
    result.problems += [problem for problem in into.problems if problem not in nested]
    if depth or isinstance(value, list):
        _report(name, value, number, result)
        return value, used
    if reader.loose:
        result.notes.append((reader.loose, f"the lines of '{name}' must be indented; some YAML parsers refuse them otherwise"))
    result.nested += into.nested
    result.notes += into.notes
    if not into.problems:
        result.remarks.append((number, f"'{name}' is written in braces, which the reference tool skills-ref refuses; one 'key: value' on each line is read everywhere"))
    return value, used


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
        match = KEY.match(line.lstrip())
        if _indent(line) != width:
            into.problems.append((here, "the keys of a mapping must be indented alike"))
            continue
        if not match:
            into.problems.append((here, f"expected 'key: value' below '{name}'"))
            continue
        try:
            key = _name(match, here, into)
            value, more = _value(key, match[5], rest[used:], width, here, into, depth + 1)
        except ValueError as error:
            into.problems.append((here, str(error)))
            key, value, more = line.strip(), "", 0
        if value is None:
            _null(key, here, into)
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
    base = next((_indent(line) for line in block if not _skipped(line)), 0)
    i = 0
    while i < len(block):
        number, line = i + 2, block[i]
        i += 1
        match = KEY.match(line.lstrip())
        if _tab(line):
            result.problems.append((number, "tabs are not allowed for indentation in YAML"))
        elif _skipped(line):
            continue
        elif _indent(line) != base:
            result.problems.append((number, "unexpected indentation"))
        elif not match:
            result.problems.append((number, "expected 'key: value'"))
        else:
            value: object = ""
            key, used = line.strip(), 0
            try:
                key = _name(match, number, result)
                if key in result.data:
                    result.problems.append((number, f"duplicate key '{key}'"))
                result.lines[key] = number
                value, used = _value(key, match[5], block[i:], base, number, result)
            except ValueError as error:
                result.problems.append((number, str(error)))
            result.data[key] = "" if value is None else value
            i += used
    return result
