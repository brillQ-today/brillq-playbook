"""The built-in tour: a skill with the usual mistakes goes through the validator, then the bundled skills."""

from __future__ import annotations

from . import __version__
from ._console import (
    bad,
    heading,
    ok,
    paint,
    quote,
    sample_files,
    say,
    table,
    title,
    try_it,
    verdict,
    warn,
    welcome,
)
from .install import bundled
from .validate import validate, validate_skill

NAME = "brillQ Playbook"
TAGLINE = "Ten skills that teach coding agents to build agent systems that hold up."
COMMANDS = [
    ("brillq-playbook demo", "a short tour on built-in sample data, no setup needed"),
    ("brillq-playbook list", "the ten skills"),
    ("brillq-playbook install --client claude", "copy them into ./.claude/skills"),
    ("brillq-playbook validate path/to/skills", "check any Agent Skill, not only these"),
    ("brillq-playbook --help", "every command and option"),
]
BROKEN = """---
name: Release_Notes
description: Helps with release notes. Use: whenever needed
version: 2
---

# Release notes

Follow [the house style](references/STYLE.md) and run `scripts/collect.py`.
""" + "Keep every entry short.\n" * 510


def intro() -> int:
    return welcome(NAME, __version__, TAGLINE, COMMANDS)


def run() -> int:
    title(NAME, TAGLINE, "demo")
    say("Agent Skills are folders of instructions that Claude Code, Codex, Gemini CLI, Copilot,")
    say("Cursor and other agents load when a task needs them. A skill written in a hurry breaks")
    say("the format in ways nobody notices until an agent ignores it. One with the usual mistakes:")
    say()
    quote("\n".join(BROKEN.splitlines()[:9]))
    say(paint(f"    ... and {len(BROKEN.splitlines()) - 9} more lines", "dim"))

    heading("The validator")
    with sample_files({"release-notes/SKILL.md": BROKEN}) as folder:
        report = validate_skill(folder / "release-notes")
    shown = {"error": bad, "warning": warn}
    for issue in sorted(report.issues, key=lambda i: (i.level != "error", i.line or 0)):
        if issue.level in shown:
            where = f"line {issue.line}: " if issue.line else ""
            text = f"{where}{issue.message}"
            shown[issue.level](text if len(text) <= 84 else text[:81] + "...")
    say(paint(f"  {report.count('error')} errors, {report.count('warning')} warnings. "
              "Each one comes with the line and what to change.", "dim"))

    heading("The ten skills in this package, through the same validator")
    skills = bundled()
    reports = {r.name: r for r in validate([skills[0].path.parent])}
    rows = []
    for skill in skills:
        checked = reports[skill.name]
        state = paint("ok", "green") if checked.ok and not checked.count("warning") else paint("problems", "red")
        rows.append((skill.name.replace("brillq-agent-", ""), state, paint(f"about {checked.tokens:,} tokens", "dim"),
                     skill.summary[:44] + ("..." if len(skill.summary) > 44 else "")))
    table(rows)
    clean = all(r.ok and not r.count("warning") for r in reports.values())
    (ok if clean else bad)(f"{len(skills)} skills, each with a checklist, gotchas and 3 test cases; commands in them are verified")

    verdict("Teach your coding agent to build agents the way careful engineers do.")
    try_it("brillq-playbook install --client claude", "brillq-playbook validate path/to/your/skills",
           lead="Install the skills, or check your own:")
    return 0 if clean and not report.ok else 1
