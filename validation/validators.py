"""The validators that run.py compares. Each one is called from Python as its own command line calls it: a folder goes in,
and what it reports comes out. Only checks that need no model are used.
"""

from __future__ import annotations

import contextlib
import io
import logging
import re
import sys
from collections.abc import Callable, Iterable
from importlib.metadata import version
from pathlib import Path
from typing import NamedTuple

from specification import FIELDS

from brillq_playbook.validate import Issue

OURS, REFERENCE = "brillQ Playbook", "skills-ref"


class Said(NamedTuple):
    level: str  # error, warning or note
    rule: bool  # whether it is about a rule of the specification
    code: str
    message: str


# The codes that are about a rule of the specification. All others are advice, or rules of one client.
SKILLCHECK_BESIDE = {"frontmatter.name.reserved-word", "frontmatter.description.person-voice", "frontmatter.description.xml-tags", "frontmatter.yaml-anchors"}
SKILLCHECK_FIELDS = {"frontmatter.field.ecosystem", "compat.claude-only"}  # notes on a field that the specification does not know; some are on "license"
SKILLLINT = {"FM001", "FM002", "FM003", "FM005", "FM006", "FM009", "FM010", "AS001", "CC001", "CC002", "CC004", "SK008"}
SKILLEVALUATOR = {"manifest_exists", "skill_discovery", "frontmatter_format", "yaml_complexity", "yaml_syntax", "frontmatter_content", "duplicate_key",
                  "frontmatter_field", "naming_convention", "name_consistency", "unknown_field"}
OF_A_CLIENT = re.compile(r"XML tags|reserved word", re.IGNORECASE)  # what the Claude API refuses; the specification allows it
PLAYBOOK = {"missing-skill-md", "encoding", "front-matter", "unknown-field", "name-missing", "name-too-long", "name-case", "name-hyphen", "name-hyphens",
            "name-characters", "name-folder", "description-missing", "description-too-long", "compatibility", "metadata", "license", "allowed-tools", "empty-body",
            "front-matter-style"}  # a number or a boolean where text is asked for
LEVELS = {"critical": "error", "high": "error", "error": "error", "medium": "warning", "warning": "warning", "low": "note", "info": "note"}


def skills_ref(folder: Path) -> list[Said]:
    from skills_ref.validator import validate
    return [Said("error", True, "", message) for message in validate(folder)]


def skillcheck(folder: Path) -> list[Said]:
    from skillcheck.core import validate
    kept = sys.modules.get("tiktoken")
    sys.modules["tiktoken"] = None  # type: ignore[assignment]  # it would download its tables to count tokens, which is not what is compared
    try:
        found = validate(folder / "SKILL.md").diagnostics
    finally:
        del sys.modules["tiktoken"]
        if kept:
            sys.modules["tiktoken"] = kept
    return [Said(LEVELS[one.severity.value], about_a_rule(one.rule, one.message), one.rule, one.message) for one in found]


def about_a_rule(code: str, message: str) -> bool:
    if code in SKILLCHECK_FIELDS:
        return not any(f"'{field}'" in message for field in FIELDS)
    return code == "parse.error" or (code.startswith("frontmatter.") and code not in SKILLCHECK_BESIDE)


def skilllint(folder: Path) -> list[Said]:
    from skilllint.plugin_validator import ADAPTERS, validate_file
    return [Said(LEVELS[str(one["severity"])], str(one["code"]) in SKILLLINT, str(one["code"]), str(one["message"]))
            for one in validate_file(folder / "SKILL.md", ADAPTERS)]


def skillevaluator(folder: Path) -> list[Said]:
    from skillevaluator.validators.schema import SchemaValidator
    return [Said(LEVELS[one.severity.value.lower()], one.check_name in SKILLEVALUATOR and not OF_A_CLIENT.search(one.message), one.check_name, one.message)
            for one in SchemaValidator().validate(folder).findings]


OTHERS: dict[str, Callable[[Path], list[Said]]] = {REFERENCE: skills_ref, "skilllint": skilllint, "SkillEvaluator": skillevaluator, "skillcheck": skillcheck}
TOOLS = (OURS, *OTHERS)
PACKAGES = {REFERENCE: ("the reference tool of the specification", "Apache-2.0"), "skilllint": ("a linter for skills and plugins", "MIT"),
            "SkillEvaluator": ("NVIDIA's evaluator, its checks that need no model", "Apache-2.0"), "skillcheck": ("a validator", "MIT")}


def from_issues(issues: Iterable[Issue]) -> list[Said]:
    """What brillQ Playbook says, in the form of the others."""
    return [Said(LEVELS[issue.level], issue.code in PLAYBOOK, issue.code, issue.message) for issue in issues]


def ask(tool: str, folder: Path) -> list[Said]:
    """What one of the others says about a folder. That it stops with an exception counts as a report about a rule."""
    logging.disable(logging.CRITICAL)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return OTHERS[tool](folder)
    except Exception as error:
        return [Said("error", True, "crash", f"stopped with {type(error).__name__}")]


def versions() -> list[dict[str, str]]:
    return [{"name": f"{name} {version(name)}, {about}", "url": f"https://pypi.org/project/{name.lower()}/", "licence": licence}
            for name, (about, licence) in PACKAGES.items()]
