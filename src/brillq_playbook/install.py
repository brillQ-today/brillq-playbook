"""The bundled skills, and installing them where agents look for skills.

Nothing is deleted: a skill folder that was changed locally, or that this
package did not install, is left alone unless ``force`` is given, and then it
is moved to a ``.skill-backups`` folder next to the skills folder.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from .frontmatter import parse

PACKAGE = "brillq-playbook"
TARGETS = {"agents": Path(".agents") / "skills", "claude": Path(".claude") / "skills"}
IGNORED = {"__pycache__", ".DS_Store"}


@dataclass(frozen=True)
class Skill:
    """A skill shipped with this package."""

    name: str
    description: str
    path: Path

    @property
    def summary(self) -> str:
        first = self.description.split(". ")[0].strip()
        return first if first.endswith(".") else first + "."


def bundled_root() -> Path:
    """The folder holding the bundled skills (installed wheel or source checkout)."""
    packaged = Path(str(files(__package__))) / "skills"
    if (packaged / "brillq-agent-architecture").is_dir():
        return packaged
    return Path(__file__).resolve().parents[2] / "skills"


def bundled() -> list[Skill]:
    """All bundled skills in alphabetical order."""
    skills = []
    root = bundled_root()
    for folder in sorted(p for p in root.iterdir() if (p / "SKILL.md").is_file()):
        data = parse((folder / "SKILL.md").read_text(encoding="utf-8")).data
        skills.append(Skill(str(data.get("name", folder.name)), str(data.get("description", "")).strip(), folder))
    return skills


def get(name: str) -> Skill:
    for skill in bundled():
        if skill.name == name:
            return skill
    names = ", ".join(s.name for s in bundled())
    raise KeyError(f"no bundled skill called '{name}'; the skills are: {names}")


def target_dir(client: str = "agents", user: bool = False, path: str | Path | None = None,
               cwd: Path | None = None) -> Path:
    """Where skills go: ``.agents/skills`` (read by many clients) or ``.claude/skills``, in the project or home folder."""
    if path:
        return Path(path).expanduser()
    if client not in TARGETS:
        raise ValueError(f"unknown client '{client}'; use one of {', '.join(TARGETS)} or give a path")
    base = Path.home() if user else Path(cwd or Path.cwd())
    return base / TARGETS[client]


def tree_hashes(folder: Path) -> dict[str, str]:
    """SHA-256 of every file in a folder, by relative path."""
    out = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file() and not (IGNORED & set(path.parts)) and path.suffix not in (".pyc", ".pyo"):
            out[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


@dataclass
class Result:
    """What happened to one skill."""

    skill: str
    status: str
    detail: str = ""
    backup: Path | None = None

    def __str__(self) -> str:
        return f"{self.skill:<34} {self.status}" + (f": {self.detail}" if self.detail else "")


def _manifest_path(target: Path) -> Path:
    return target / f".{PACKAGE}.json"


def _read_manifest(target: Path) -> dict:
    path = _manifest_path(target)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def _changed(current: dict[str, str], recorded: dict[str, str]) -> list[str]:
    keys = set(current) | set(recorded)
    return sorted(k for k in keys if current.get(k) != recorded.get(k))


def _copy(source: Path, dest: Path) -> None:
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store"))


def install(skills: list[Skill], target: Path, version: str, force: bool = False, dry_run: bool = False) -> list[Result]:
    """Copy skills into the target folder and record what was installed."""
    manifest = _read_manifest(target)
    records = manifest.get("skills", {})
    results = []
    for skill in skills:
        dest = target / skill.name
        new = tree_hashes(skill.path)
        if not dest.exists():
            if not dry_run:
                target.mkdir(parents=True, exist_ok=True)
                _copy(skill.path, dest)
            results.append(Result(skill.name, "installed"))
        else:
            current = tree_hashes(dest)
            record = records.get(skill.name)
            if current == new:
                results.append(Result(skill.name, "up to date"))
            elif record and current == record.get("files"):
                if not dry_run:
                    shutil.rmtree(dest)
                    _copy(skill.path, dest)
                results.append(Result(skill.name, "updated", f"from {record.get('version', 'an earlier version')}"))
            else:
                reason = (f"changed locally ({', '.join(_changed(current, record.get('files', {}))[:4])})"
                          if record else "the folder exists and was not installed by this package")
                if not force:
                    results.append(Result(skill.name, "skipped", reason + "; use --force to replace it (the old folder is kept as a backup)"))
                    continue
                backup = target.parent / ".skill-backups" / f"{skill.name}-{time.strftime('%Y%m%d-%H%M%S')}"
                if not dry_run:
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(dest), str(backup))
                    _copy(skill.path, dest)
                results.append(Result(skill.name, "replaced", f"{reason}; the old folder is in {backup}", backup))
        records[skill.name] = {"version": version, "files": new}
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
        manifest = {"package": PACKAGE, "version": version, "skills": records}
        _manifest_path(target).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return results


def status(skills: list[Skill], target: Path, version: str) -> list[Result]:
    """Compare installed skills with the bundled ones."""
    records = _read_manifest(target).get("skills", {})
    results = []
    for skill in skills:
        dest = target / skill.name
        record = records.get(skill.name)
        if not dest.exists():
            results.append(Result(skill.name, "not installed"))
            continue
        current = tree_hashes(dest)
        if current == tree_hashes(skill.path):
            results.append(Result(skill.name, "up to date"))
        elif not record:
            results.append(Result(skill.name, "not from this package", "a folder with this name exists"))
        elif current != record.get("files"):
            results.append(Result(skill.name, "changed locally", ", ".join(_changed(current, record.get("files", {}))[:6])))
        else:
            results.append(Result(skill.name, "older version", f"{record.get('version')} installed, {version} available"))
    return results
