"""The picture and the report of validated skills: the worst one marked with a red pen, all of them on a shelf."""

from __future__ import annotations

import re
from collections.abc import Container, Sequence
from pathlib import Path

from ._stage import Stage, cell, grid, page, section
from .validate import Issue, Report, inside

_SAID = {"name-case": "lowercase letters only", "name-characters": "no underscores or signs", "name-folder": "not the name of its folder",
         "front-matter": "strict YAML rejects this", "unknown-field": "no such field", "description-short": "says too little to choose by",
         "description-trigger": "does not say when to use it", "long-body": "too long, move details out", "path-outside error": "leads nowhere",
         "path-outside warning": "outside the skill folder", "allowed-tools warning": "spaces, not commas", "repeated-text": "says the same things twice",
         "description-clash": "same description as another", "name-reserved": "a reserved word",
         "description-tags": "no tags in here", "hidden-text error": "text that nobody sees",
         "hidden-text warning": "characters that nobody sees"}
_ORDER = {"error": 0, "warning": 1, "info": 2}


def _lines(report: Report) -> list[str]:
    folder = report.path if report.path.is_dir() else report.path.parent
    source = Path(folder, "SKILL.md")
    try:
        return source.read_text(encoding="utf-8", errors="replace").expandtabs(4).splitlines() if inside(folder, source) else []
    except OSError:
        return []


def _remark(issue: Issue, shown: Container[int]) -> tuple[int, str]:
    """The line of the page to mark, or 0, and what is wrong, short enough for a margin."""
    own = issue.file in ("SKILL.md", "skill.md")
    line = issue.line if own and issue.line and issue.line in shown else 0
    pair = re.match(r"(contradicts (?:line (\d+)|the description))(?: of (\S+?))?,", issue.message)
    if pair is None:
        return line, _short(issue)
    if line:
        return line, pair[1]
    file = issue.file.rsplit("/", 1)[-1]  # the later of the two is not on the page: mark the earlier one when it is
    who = f"line {issue.line}" if own else file if len(file) < 16 else "a reference"
    other = int(pair[2] or 0) if own or pair[3] == "SKILL.md" else 0
    return (other, f"{who} says otherwise") if other in shown else (0, f"{who} {pair[1]}")


def _short(issue: Issue) -> str:
    if issue.code == "missing-file":
        name = issue.message.split(" ", 1)[0].rsplit("/", 1)[-1]
        return f"{name if len(name) < 22 else 'this file'} is not there"
    return _SAID.get(issue.code) or _SAID.get(f"{issue.code} {issue.level}") or issue.message.split(". ")[0].split("; ")[0].split(" (")[0]


def draw(reports: Sequence[Report]) -> Stage:
    """Draw the skills with the size of each, and next to them the page that needs the most work, with remarks."""
    broken = [r for r in reports if not r.ok]
    weak = [r for r in reports if r.ok and r.count("warning")]
    total = len(reports)
    skills = f"{total} skill{'' if total == 1 else 's'}"
    if broken:
        marked = "an agent may never load" if len(broken) == 1 else "agents may never load"
        verdict = f"{len(broken)} of {skills} {marked}."
    elif weak:
        marked = f"{len(weak)} could be better"
        verdict = f"{skills[0].upper()}{skills[1:]}, all valid, {marked}."
    else:
        marked = "ready to use"
        verdict = f"{skills[0].upper()}{skills[1:]}, {marked}."
    worst = min([*broken, *weak], key=lambda r: (-r.count("error"), -r.count("warning")), default=None)
    ranked = sorted(reports, key=lambda r: (r.ok, not r.count("warning")))[:11]
    stage = Stage(1200, 640, f"brillQ Playbook: {verdict}", "The checked skills, and the page of the one that needs the most work with remarks in the margin.")
    top = stage.heading("Playbook", verdict, marked, "", "bad" if broken else "good") + 28
    if worst is None:
        _shelf(stage, ranked, 60, top, 1080, 2)
        return stage
    _marked_page(stage, worst, 60, top, 700, 600 - top)
    _shelf(stage, ranked, 830, top, 310, 1)
    return stage


def _marked_page(stage: Stage, report: Report, x: float, top: float, wide: float, tall: float) -> None:
    """The first lines of the skill as they are, with loops and remarks where the problems lie."""
    lines = _lines(report)
    page_wide = 392.0
    stage.box(x, top, page_wide, tall, at=0.3)
    stage.box(x + 7, top + 7, page_wide, tall, "faint", "none", 1.5, 0.2)
    pitch = 26.0
    fits = int((tall - 24) / pitch)
    spots: dict[int, float] = {}
    for number, line in enumerate(lines[:fits]):
        y = top + 30 + pitch * number
        spots[number + 1] = y
        stage.text(x + 18, y, line, 14, "mono", at=0.4 + number * 0.04, limit=page_wide - 34)
    telling = sorted((i for i in report.issues if i.level != "info"), key=lambda i: _ORDER[i.level])
    by_line: dict[int, list[tuple[Issue, str]]] = {}
    for issue in telling:
        line_number, remark = _remark(issue, spots)
        by_line.setdefault(line_number, []).append((issue, remark))
    groups = [(n, by_line[n][:3]) for n in sorted(by_line, key=lambda n: n or 9999)]
    while sum(len(g) for _, g in groups) > 9:
        groups.pop()
    left = sum(26 * len(group) + 12 for _, group in groups)
    seen = top + 8.0
    start, room = x + page_wide + 50, wide - page_wide - 60
    for number, (line_number, group) in enumerate(groups):
        at = 1.1 + number * 0.35
        colour = "red" if group[0][0].level == "error" else "goldtext"
        height = 26 * len(group) + 12
        aim = spots.get(line_number, top + tall - 40)
        y = max(seen, min(aim - 6, top + tall - left))
        for place, (issue, remark) in enumerate(group):
            stage.text(start, y + 10 + 26 * place, remark, 25, "hand", "red" if issue.level == "error" else "goldtext", at=at + 0.3 + 0.1 * place, limit=room)
        if line_number:
            length = min(page_wide - 34, len(lines[line_number - 1]) * 14 * 0.6 + 4)
            stage.line((x + 16, aim + 6), (x + 16 + length, aim + 6), colour, 2.4, at, twice=True)
            stage.arrow((start - 8, y + 4), (x + 16 + length + 12, aim + 1), colour, at + 0.2, 0.05)
        seen = y + height
        left -= height


def _shelf(stage: Stage, reports: Sequence[Report], x: float, top: float, wide: float, columns: int) -> None:
    """Every skill in a row: a tick or a cross, its name, and a bar for the tokens it costs when it is loaded."""
    heaviest = max((r.tokens for r in reports), default=1) or 1
    rows = (len(reports) + columns - 1) // columns
    pitch = min(76.0, (596 - top) / max(1, rows))
    across = wide / columns
    size = 16.0 if columns == 1 else 19.0
    stage.text(x + wide, top - 8, "tokens when loaded", 14, colour="soft", anchor="end", at=0.4)
    for number, report in enumerate(reports):
        left, y = x + across * (number // rows), top + 18 + pitch * (number % rows)
        at = 0.6 + number * 0.12
        if not report.ok:
            stage.cross(left + 8, y - 5, 14, "red", at + 0.3)
        else:
            stage.tick(left, y - 4, 17, "goldtext" if report.count("warning") else "green", at + 0.3)
        room = across - (40 if columns > 1 else 0)
        stage.text(left + 28, y, report.name or report.path.name, size, at=at, limit=room - 90)
        stage.text(left + room, y, f"{report.tokens:,}", 14, "mono", "soft", "end", at)
        length = (room - 28) * report.tokens / heaviest
        stage.area([(left + 28, y + 8), (left + 28 + length, y + 8), (left + 28 + length, y + 13), (left + 28, y + 13)],
                   "red" if not report.ok else "gold", at + 0.2)


def html(reports: Sequence[Report]) -> str:
    """The HTML report: the picture, every skill and every remark with its file and line."""
    facts = [("Skills", len(reports)), ("Valid", sum(r.ok for r in reports)), ("Errors", sum(r.count("error") for r in reports)),
             ("Warnings", sum(r.count("warning") for r in reports)), ("Notes", sum(r.count("info") for r in reports))]
    tones = {"error": "bad", "warning": "warn", "info": "soft"}
    skills = [[cell(r.name or r.path.name, "code"), cell("valid" if r.ok else "invalid", "good" if r.ok else "bad"), cell(f"{r.tokens:,}"), cell(r.lines), cell(r.description)]
              for r in reports]
    remarks = [[cell(i.level, tones[i.level]), cell(r.name or r.path.name, "code"), cell(f"{i.file}:{i.line}" if i.line else i.file, "code"), cell(i.message)]
               for r in reports for i in sorted(r.issues, key=lambda i: (_ORDER[i.level], i.file, i.line or 0))]
    return page(draw(reports), facts, [section("Remarks", grid(["Level", "Skill", "Where", "What to change"], remarks) if remarks else "<p>None.</p>"),
                                       section("Skills", grid(["Skill", "", "Tokens", "Lines", "Description"], skills))], "brillq-playbook")
