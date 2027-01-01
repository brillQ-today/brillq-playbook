"""Check Agent Skills against the specification and for problems that make them work badly.

Errors break the specification or a client. Warnings make a skill load too much,
trigger badly or point at files that are not there. Notes are worth a look.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from .frontmatter import parse

ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SKILL_DIRS = ("scripts", "references", "assets")
# The lengths are limited so that a file made to be slow (thousands of open brackets) takes no longer than any other.
LINK = re.compile(r"(?<!!)\[[^\]]{0,500}\]\(\s{0,50}(?:<([^<>]{1,500})>|([^)\s<>]{1,500}))(?:\s{1,50}(?:\"[^\"]{0,500}\"|'[^']{0,500}'))?\s{0,50}\)")
IMAGE = re.compile(r"!\[[^\]]{0,500}\]\(\s{0,50}(?:<([^<>]{1,500})>|([^)\s<>]{1,500}))")
MENTION = re.compile(r"(?<![\w./-])((?:scripts|references|assets)/[\w./-]{0,300}\w)")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
PATTERN = re.compile(r"[-./]*[<*{$\[\u2026]|:\d")  # what follows the fixed part of references/<name>.md or a line number
STAND_IN = re.compile(r"/(?:\w|foo|bar|name|file|filename)\.\w+$|/node_modules\b", re.I)
OF_ANOTHER = re.compile(r"(?:(?<!\bthe skill)(?<!\bthis skill)['\u2019]s|\b(?:its|their))[\s`*#(\"]*$")  # the build skill's `references/x.md`
ABSOLUTE = re.compile(r"[/\\]|[A-Za-z]:[/\\]")  # never looked up: it may name a folder on another computer
MODULE = re.compile(r"(?<![\w.])(scripts(?:\.[A-Za-z_]\w*)+)")
DOCUMENT = re.compile(r"(?<![\w-])-*(\w[\w-]*\.md)\b")
BARE = re.compile(r"`([\w.-]+\.(?:py|sh|js|mjs|ts|md|json|txt|csv|ya?ml|html|xsd))`")
TRIGGER = re.compile(r"""  # the usual ways to say when a skill is of use
    \b(?<!not\ )(?:use|used|invoke|load|read|activate|consult)
        (?:\ (?:it|this|only|also|proactively|automatically|(?:this|the)(?:\ [\w./-]+){0,3}\ (?:skill|guide|playbook|workflow|reference))){0,3}
        \ (?:for|to|if|before|after|on|during|over|instead|first|any\ ?time|with|in|as)\b
    | \b(?:use|used|applies|applicable|activates?|invoked?|triggers?|load|apply|run|read|relevant|useful|needed|helpful)\b[^.;:]{0,60}?\bwhen(?:ever)?\b
    | \bwhen\ (?:the\ user|a\ user|users|you|your|someone|anyone|an\ agent|working|building|reviewing|asked)\b
    | \bwhenever\b | (?-i:\bWHEN\b) | (?:^|[.:;(\u2014]\s+)when\b
    | \btrigger(?:s|ed)?(?:\ (?:on|for|if|after|by|even|phrases?|key\ ?words?|terms?|words?|include|examples?)\b|:) | \bapplies\ to\b
    | \bfor\ (?:[\w/-]+\ ){0,2}(?:tasks?|requests?|questions?|work)\ (?:about|that|on|involving|like|such\ as)\b
    | \bif\ (?:the\ user|a\ user|users|you|someone)\b | \busers?\ (?:asks?|wants?|needs?|says?|mentions?|requests?)\b
    | \buse\ [\w./\ -]{1,80}\ instead\b""", re.I | re.X)
EXECUTABLE = (b"\x7fELF", b"MZ", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
MAX_LINES, MAX_TOKENS, MAX_FILE = 500, 5000, 1_000_000


@dataclass
class Issue:
    """One problem in one skill."""

    level: str
    code: str
    message: str
    file: str = "SKILL.md"
    line: int | None = None

    def __str__(self) -> str:
        where = f"{self.file}:{self.line}" if self.line else self.file
        return f"{self.level.upper():<7} {self.code} [{where}]: {self.message}"

    def to_dict(self) -> dict[str, Any]:
        return {"level": self.level, "code": self.code, "message": self.message, "file": self.file, "line": self.line}


@dataclass
class Report:
    """The result for one skill folder."""

    path: Path
    name: str | None = None
    description: str = ""
    tokens: int = 0
    lines: int = 0
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(i.level == "error" for i in self.issues)

    def count(self, level: str) -> int:
        return sum(i.level == level for i in self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {"path": str(self.path), "name": self.name, "ok": self.ok, "tokens": self.tokens,
                "lines": self.lines, "issues": [i.to_dict() for i in self.issues]}


def estimate_tokens(text: str) -> int:
    """A rough token count (about four characters per token for English prose and code)."""
    return max(1, round(len(text) / 4)) if text else 0


def find_skills(paths: list[Path], depth: int = 4) -> list[Path]:
    """Skill folders in the given paths: a skill folder, a SKILL.md file, or folders holding skills."""
    found: list[Path] = []
    for path in paths:
        path = Path(path)
        if path.is_file() and path.name.lower() == "skill.md":
            found.append(path.parent)
        elif (path / "SKILL.md").is_file() or (path / "skill.md").is_file():
            found.append(path)
        elif path.is_dir():
            found.extend(_walk(path, depth))
    unique: dict[Path, Path] = {}
    for item in found:
        unique.setdefault(item.resolve(), item)
    return list(unique.values())


def _walk(root: Path, depth: int) -> list[Path]:
    if depth < 0:
        return []
    out = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or (child.name.startswith(".") and child.name not in (".agents", ".claude")):
            continue
        if child.name in ("node_modules", "__pycache__", ".git", "venv", ".venv"):
            continue
        if (child / "SKILL.md").is_file() or (child / "skill.md").is_file():
            out.append(child)
        else:
            out.extend(_walk(child, depth - 1))
    return out


def _check_name(name: object, folder: Path, report: Report, line: int | None, reported: bool) -> None:
    def add(code: str, message: str, level: str = "error") -> None:
        report.issues.append(Issue(level, code, message, line=line))

    if not isinstance(name, str) or not name.strip():
        if not reported:
            add("name-missing", "the name field is required" if name in (None, "") else "the name must be text")
        return
    name = unicodedata.normalize("NFKC", name.strip())
    report.name = name
    if len(name) > 64:
        add("name-too-long", f"the name has {len(name)} characters; the limit is 64")
    if name != name.lower():
        add("name-case", "the name must be lowercase")
    if name.startswith("-") or name.endswith("-"):
        add("name-hyphen", "the name must not start or end with a hyphen")
    if "--" in name:
        add("name-hyphens", "the name must not contain two hyphens in a row")
    if not all(c.isalnum() or c == "-" for c in name):
        add("name-characters", "the name may contain only letters, digits and hyphens")
    elif not name.isascii():
        add("name-ascii", "some clients accept only a-z, 0-9 and hyphens in names", "warning")
    called = os.path.basename(os.path.abspath(folder))  # "." has a name too
    if unicodedata.normalize("NFKC", called) != name:
        add("name-folder", f"the folder is called '{called}' but the name is '{name}'; they must match")


def _foreign(text: str) -> bool:
    """Whether a text is written in another language than English."""
    letters = [char for char in text if char.isalpha()]
    return sum(char > "\u024f" for char in letters) > 0.2 * len(letters) or (
        len(text) >= 60 and not re.search(r"\b(the|and|with|for|from|of|or)\b", text, re.I))


def _check_description(text: object, report: Report, line: int | None, reported: bool) -> None:
    def add(level: str, code: str, message: str) -> None:
        report.issues.append(Issue(level, code, message, line=line))

    if not isinstance(text, str) or not text.strip():
        if not reported:
            add("error", "description-missing", "the description field is required" if text in (None, "") else "the description must be text")
        return
    text = text.strip()
    report.description = text
    if len(text) > 1024:
        add("error", "description-too-long", f"the description has {len(text)} characters; the limit is 1024")
    if sum(3 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text) < 60:  # a Chinese character says more than a letter
        add("warning", "description-short", "a description this short gives agents little to decide when to use the skill")
    if not TRIGGER.search(text) and not _foreign(text):
        add("warning", "description-trigger", "say when to use the skill (for example 'Use when ...'); agents choose skills by the description alone")
    if re.match(r"^(i|we)\b|^(this skill|helps)\b", text, re.I):
        add("info", "description-wording", "start with what the skill does ('Reviews ...', 'Builds ...'); the description is read next to many others")


def inside(folder: Path, path: Path) -> bool:
    """Whether a path is in the folder once its links are followed. Nothing else is read, so a skill made by a
    stranger cannot put other files of this computer into a report."""
    return folder.resolve() in path.resolve().parents


def _there(path: Path) -> bool:
    try:
        return path.exists()
    except (OSError, ValueError):  # a name that no file can have
        return False


def _real(path: Path) -> Path:
    """The path with its links followed. Unlike resolve() it also works when links point at each other."""
    try:
        return Path(os.path.realpath(path))
    except OSError:  # longer than Windows allows
        return Path(os.path.abspath(path))


def _target(match: re.Match[str], base: Path) -> str:
    """The file a link names, without the anchor and with %20 and the like read as characters."""
    target = str(match.group(match.lastindex or 0)).split("#")[0]
    if ABSOLUTE.match(target):
        return target
    if match.re is MENTION and not _there(base / target):
        whole = str(re.compile(r"[^`\n]+").findall(match.string, match.start(), match.start() + 255)[0]).strip()
        return whole if _there(base / whole) else target  # a name with spaces, up to the end of the code
    return target if _there(base / target) else unquote(target).replace("\0", "")


def _elsewhere(line: str, match: re.Match[str], before: str, in_code: bool) -> bool:
    """Whether the text around a path says that it is not a file of the skill."""
    if PATTERN.match(line, match.end()) or STAND_IN.search(match[1]):
        return True  # a pattern or a placeholder
    if OF_ANOTHER.search(f"{before[-60:]}\n{line[max(0, match.start() - 60):match.start()]}"):
        return True
    # words with a slash between them, such as assets/variants
    return not in_code and "." not in match[1].rsplit("/", 1)[-1] and not line.startswith("/", match.end())


def _references(body: str, folder: Path, report: Report, body_line: int) -> set[Path]:
    """Local files the body points to; report the ones that are missing or outside the skill."""
    referenced: set[Path] = set()
    for match in MODULE.finditer(body):
        module = folder / (match.group(1).replace(".", "/") + ".py")
        if _there(module):
            referenced.add(module.resolve())
    names = set(BARE.findall(body)) | set(DOCUMENT.findall(body))
    if names:
        for path in folder.rglob("*"):
            if path.is_file() and path.name in names and path.name != "SKILL.md":
                referenced.add(path.resolve())
    root = folder.resolve()
    fence = ""
    reported: set[str] = set()
    lines = body.split("\n")
    start = 0  # of the paragraph

    @cache
    def neighbours() -> set[str]:
        return {path.parent.name for path in root.parent.glob("*/SKILL.md")}

    @cache
    def named(start: int) -> list[Path]:
        """The skills next to this one that a paragraph names."""
        end = next((at for at in range(start, len(lines)) if not lines[at].strip()), len(lines))
        return [root.parent / name for name in neighbours() & set(re.findall(r"[a-z0-9][a-z0-9-]*", "\n".join(lines[start:end])))]

    for at, line in enumerate(lines):
        number = body_line + at
        if not line.strip():
            start = at + 1

        def add(level: str, code: str, message: str, line: int = number) -> None:
            report.issues.append(Issue(level, code, message, line=line))

        marker = FENCE.match(line)
        if marker and not fence:
            fence = marker[1]
            continue
        if marker and marker[1].startswith(fence) and not marker[2].strip():
            fence = ""
            continue
        text = line if fence else CODE.sub(lambda code: "\0" * len(code[0]), line)  # code that shows a link is not a link
        links = [] if fence else [*LINK.finditer(text), *IMAGE.finditer(text)]
        for link in links:  # their targets are checked as links
            line = line[:link.start()] + " " * len(link[0]) + line[link.end():]
        for explicit, matches in ((True, links), (False, MENTION.finditer(line))):
            for match in matches:
                target = _target(match, folder)
                absolute = ABSOLUTE.match(target)
                if not target or (re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) and not absolute):
                    continue
                if explicit and "/" not in target and "." not in target:
                    continue  # a placeholder such as [Title](URL), not a file
                if target in reported:
                    continue
                if absolute:
                    add("error", "absolute-path", f"{target} is an absolute path; use a path relative to the skill folder")
                    reported.add(target)
                    continue
                resolved = _real(folder / target)
                within = resolved == root or root in resolved.parents
                if within and _there(resolved):
                    referenced.add(resolved)
                    continue
                if not within and _there(resolved):
                    add("warning", "path-outside", f"{target} lies outside the skill folder and is missing when the skill is installed alone")
                elif not within:
                    add("error", "path-outside", f"{target} points outside the skill folder, and nothing is there")
                elif explicit:
                    add("error", "missing-file", f"{target} does not exist")
                elif _elsewhere(line, match, lines[at - 1] if at else "", bool(fence) or text[match.start()] == "\0"):
                    continue
                elif any(_there(skill / match[1]) for skill in named(start)):
                    continue  # a file of the skill next to this one
                else:  # often a file of the project, of another skill, or one that the skill writes
                    add("info", "missing-file", f"{target} is mentioned but is not in the skill; if it belongs elsewhere, say where")
                reported.add(target)
    return referenced


def _indirect(folder: Path, referenced: set[Path]) -> set[Path]:
    """Files mentioned by the reference files SKILL.md points to (one level further)."""
    found: set[Path] = set()
    for doc in [p for p in referenced if p.suffix == ".md" and p.is_file() and inside(folder, p)]:
        text = doc.read_text(encoding="utf-8", errors="replace")
        for pattern in (MENTION, LINK):
            for match in pattern.finditer(text):
                for base in (folder, doc.parent):
                    target = _target(match, base)
                    if not ABSOLUTE.match(target) and _there(base / target):
                        found.add((base / target).resolve())
    return found


def _check_files(folder: Path, referenced: set[Path], report: Report) -> None:
    root = folder.resolve()
    reachable = referenced | _indirect(folder, referenced)
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder).as_posix()
        if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
            continue
        if path.is_symlink():
            if not path.exists():
                report.issues.append(Issue("warning", "symlink-broken", "the link points at nothing", rel))
                continue
            target = path.resolve()
            if root not in target.parents:
                report.issues.append(Issue("error", "symlink-outside", f"the link points outside the skill folder ({target})", rel))
            continue
        if not path.is_file():
            continue
        size = path.stat().st_size
        if size > MAX_FILE:
            report.issues.append(Issue("warning", "large-file", f"{size:,} bytes; large files slow down installs and reviews", rel))
        with path.open("rb") as handle:
            head = handle.read(4)
        if head.startswith(EXECUTABLE):
            report.issues.append(Issue("warning", "binary-executable", "a compiled program cannot be reviewed before it runs; ship source scripts", rel))
        top = rel.split("/")[0]
        direct = rel.count("/") == 1 and path.name != "__init__.py"
        if top in SKILL_DIRS and direct and path.resolve() not in reachable:
            report.issues.append(Issue("info", "unreferenced-file", "SKILL.md does not mention this file, so agents will not know when to read it", rel))
        if top == "references" and path.suffix == ".md" and path.resolve() in referenced:
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in LINK.finditer(text):
                linked = _target(match, path.parent)
                if linked and not re.match(r"[a-z][a-z0-9+.-]*:", linked, re.I) and not ABSOLUTE.match(linked) and _there(path.parent / linked):
                    report.issues.append(Issue("info", "nested-reference", f"links on to {linked}; keep references one level deep from SKILL.md", rel))
                    break


def _check_evals(folder: Path, name: str | None, report: Report) -> None:
    """Test cases as the guide of agentskills.io describes them. They are no part of the specification, so nothing here is an error."""
    path = folder / "evals" / "evals.json"
    if not path.exists() or not inside(folder, path):
        return
    rel = "evals/evals.json"

    def add(code: str, message: str, level: str = "warning") -> None:
        report.issues.append(Issue(level, code, message, rel))

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        add("evals-json", f"not valid JSON: {error}")
        return
    if not isinstance(data, dict) or not isinstance(data.get("evals"), list) or not data["evals"]:
        add("evals-format", "not in the format of the evaluation guide, an object with a list of test cases called 'evals'")
        return
    if name and data.get("skill_name") not in (None, name):
        add("evals-skill-name", f"skill_name is '{data.get('skill_name')}' but the skill is '{name}'")
    seen: list[object] = []
    for index, case in enumerate(data["evals"], 1):
        label = f"eval {case.get('id', index) if isinstance(case, dict) else index}"
        if not isinstance(case, dict):
            add("evals-format", f"{label} is not an object")
            continue
        if case.get("id") in seen:
            add("evals-id", f"{label}: the id is used twice")
        seen.append(case.get("id"))
        if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
            add("evals-prompt", f"{label} has no prompt")
        if not isinstance(case.get("expected_output"), str) or not case["expected_output"].strip():
            add("evals-expected", f"{label} does not describe the expected output")
        files = case.get("files") or []
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            add("evals-files", f"{label}: files must be a list of paths")
            files = []
        for item in files:
            file = item.replace("\0", "")
            places = [] if ABSOLUTE.match(file) else [_real(base / file) for base in (folder, path.parent)]  # both are in use
            within = [place for place in places if folder.resolve() in place.parents]
            if any(map(_there, within)):
                continue
            if places and places[0] in within:
                add("evals-file", f"{label}: {item} does not exist")
            else:
                add("evals-file-outside", f"{label}: {item} is outside the skill folder")
        assertions = case.get("assertions")
        if assertions is None:
            add("evals-assertions", f"{label} has no assertions yet", "info")
        elif not isinstance(assertions, list) or not all(isinstance(a, str) and a.strip() for a in assertions):
            add("evals-assertions", f"{label}: assertions must be a list of non-empty strings")


def validate_skill(folder: Path) -> Report:
    """Check one skill folder."""
    folder = Path(folder)
    report = Report(folder)
    skill_md = folder / "SKILL.md"
    if not skill_md.exists():
        if (folder / "skill.md").exists():
            skill_md = folder / "skill.md"
            report.issues.append(Issue("warning", "file-name", "name the file SKILL.md; some clients look only for that name", "skill.md"))
        else:
            report.issues.append(Issue("error", "missing-skill-md", "the folder has no SKILL.md"))
            return report
    if not inside(folder, skill_md):
        report.issues.append(Issue("error", "symlink-outside", f"the link points outside the skill folder ({skill_md.resolve()}), so it was not read", skill_md.name))
        return report
    raw = skill_md.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        text = raw.decode("utf-8", errors="replace")
        report.issues.append(Issue("error", "encoding", "the file is not UTF-8 text; save it as UTF-8",
                                   line=raw.count(b"\n", 0, error.start) + 1))
    parsed = parse(text)
    data = parsed.data
    unknown = dict.fromkeys(key for key in data if key not in ALLOWED)
    nested = set(parsed.nested)
    for number, message in parsed.problems:
        if parsed.owner(number) in unknown and (number, message) in nested:
            continue  # the field itself is reported
        report.issues.append(Issue("error", "front-matter", message, line=number))
    for number, message in parsed.notes:
        if parsed.owner(number) in unknown:
            continue
        report.issues.append(Issue("warning", "front-matter-style", message, line=number))
    for number, message in parsed.remarks:
        if parsed.owner(number) == "metadata":  # elsewhere a mapping is a mistake of its own
            report.issues.append(Issue("info", "front-matter-style", message, line=number))
    reported = {parsed.owner(number) for number, _ in parsed.problems}  # one message for one mistake
    for key in unknown:
        report.issues.append(Issue("error", "unknown-field", f"'{key}' is not a field of the Agent Skills specification", line=parsed.lines.get(key)))
    _check_name(data.get("name"), folder, report, parsed.lines.get("name"), "name" in reported)
    _check_description(data.get("description"), report, parsed.lines.get("description"), "description" in reported)
    compatibility = data.get("compatibility")
    if compatibility is not None and "compatibility" not in reported and (
            not isinstance(compatibility, str) or not 1 <= len(compatibility.strip()) <= 500):
        report.issues.append(Issue("error", "compatibility", "compatibility must be text of 1 to 500 characters", line=parsed.lines.get("compatibility")))
    metadata = data.get("metadata")
    if metadata is not None and not isinstance(metadata, dict) and "metadata" not in reported:
        report.issues.append(Issue("error", "metadata", "metadata must be a mapping of keys to text values", line=parsed.lines.get("metadata")))
    for key in ("license", "allowed-tools"):
        value = data.get(key)
        if key in data and key not in reported and (not isinstance(value, str) or not value.strip()):
            report.issues.append(Issue("error", key, f"{key} must be non-empty text", line=parsed.lines.get(key)))
    tools = data.get("allowed-tools")
    if isinstance(tools, str) and "," in re.sub(r"\([^()]*\)", "", tools):
        report.issues.append(Issue("warning", "allowed-tools", "the specification puts spaces between the tools, not commas; a client may take a comma for a part of the name", line=parsed.lines.get("allowed-tools")))
    body = parsed.body
    report.lines = len(body.splitlines())
    report.tokens = estimate_tokens(body)
    if not body.strip():
        report.issues.append(Issue("error", "empty-body", "the skill has no instructions after the front matter"))
    if report.lines > MAX_LINES:
        report.issues.append(Issue("warning", "long-body", f"{report.lines} lines; keep SKILL.md under {MAX_LINES} and move details to references/"))
    if report.tokens > MAX_TOKENS:
        report.issues.append(Issue("warning", "large-body", f"about {report.tokens:,} tokens are loaded on every use; aim for under {MAX_TOKENS:,}"))
    referenced = _references(body, folder, report, parsed.body_line)
    _check_files(folder, referenced, report)
    _check_evals(folder, report.name, report)
    return report


def validate(paths: list[Path]) -> list[Report]:
    """Check every skill found in the paths, including name clashes between them."""
    reports = [validate_skill(folder) for folder in find_skills([Path(p) for p in paths])]
    by_name: dict[str, list[Report]] = {}
    for report in reports:
        if report.name:
            by_name.setdefault(report.name, []).append(report)
    for name, same in by_name.items():
        if len(same) > 1:
            for report in same:
                others = ", ".join(str(r.path) for r in same if r is not report)
                report.issues.append(Issue("error", "name-clash", f"'{name}' is also the name of {others}; an agent can load only one of them"))
    return reports
