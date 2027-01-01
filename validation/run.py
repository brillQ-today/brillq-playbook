"""Check public Agent Skills with the reference tool of the specification and with `brillq-playbook validate`.

The skills are those of the 42 repositories that a public list names as official collections. The reference tool is
skills-ref, which the authors of the specification publish.

    python validation/run.py                measure, print the tables, write results.json
    python validation/run.py --check        measure again and compare with results.json
    python validation/run.py --show NAME    print what is found in one skill, for example "anthropics/skills/skills/pdf"

README.md says what is measured and what is not.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import multiprocessing
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import unicodedata
from collections.abc import Callable, Container, Iterable
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

import effect
import yaml
from effect import table
from skills_ref.validator import validate

from brillq_playbook import validate_skill

HERE = Path(__file__).resolve().parent
BASE = 100  # skills for the test with one rule broken at a time
SAMPLE = 40  # findings read by hand

# The repositories in the table "Official Skills" of github.com/libukai/awesome-agent-skills at 3159af9b (25 October
# 2026), each at the commit that was the head of its default branch on 30 December 2026. The table names one more,
# replicate/skills, which cannot be downloaded without an account.
REPOSITORIES = {
    "ClickHouse/agent-skills": ("2ffc33593fe04ea9325a8e537b3839f6ebb7ad11", "Apache-2.0"),
    "NVIDIA/skills": ("8ddc5575d8af8bab9c21dd2641c02e559b1fd6a0", "Apache-2.0 (code), CC-BY-4.0 (text)"),
    "WordPress/agent-skills": ("e6d9f2b65f9d18c991c697423268418bf73cd498", "GPL-2.0-or-later"),
    "amd/skills": ("07048dfef0f0945bd5935cfca55bb062a5227f0e", "MIT"),
    "anthropics/skills": ("719bc4d770751e89b8937629f83a2f87bcdef070", "stated in each skill"),
    "aws/agent-toolkit-for-aws": ("aab2ced90d3e14d020b6d8924112920268eceb08", "Apache-2.0"),
    "better-auth/skills": ("20c9e88a5c007461a703f1c213572b073196113e", "none stated"),
    "black-forest-labs/skills": ("8907d515b0ac270a988ec7a239add81ee13d6cba", "MIT"),
    "browser-use/browser-use": ("fb2d8d0d31b2ad1203c291c9f304a53e833d360f", "MIT"),
    "cloudflare/skills": ("632f781b4a1f889050af7dbf70e83375135ba1ad", "Apache-2.0"),
    "databricks/databricks-agent-skills": ("2ec0d4e8041609e335cd04805504ef8a6370c6c9", "Databricks License"),
    "elastic/agent-skills": ("73360597b91126b30626295178c943d6df685795", "Apache-2.0"),
    "elevenlabs/skills": ("0b96c4747da23706eb3dcd1a305f3424417d3c10", "MIT"),
    "expo/skills": ("759923e0f388dbdab41d014a47fbf87a74bf6621", "MIT"),
    "firecrawl/cli": ("698f371569be222cd326355edb9deab8ae48a98f", "ISC"),
    "getsentry/skills": ("6bc9c0e69772c3511c424a063e78f396566927dd", "Apache-2.0"),
    "google-gemini/gemini-skills": ("f4f25e3c8b55af599231b0a00f97dfd56d031cb2", "Apache-2.0"),
    "google/skills": ("a1997c6750fd9130f05c22ec68b7e0afff743cf4", "Apache-2.0"),
    "greensock/gsap-skills": ("aed9cfd3277740755f6bfc1155c7aa645403b760", "MIT"),
    "hardhackerlabs/podwise-cli": ("a9cd161ac7878815a79354769d7d1c6a0fc99d93", "MIT"),
    "hashicorp/agent-skills": ("5e30fa5c867ba6777c37e4206babfd08049c396f", "MPL-2.0"),
    "huggingface/skills": ("a59341a672191f53d63157755606af3c3c3b2194", "Apache-2.0"),
    "kepano/obsidian-skills": ("43d0e1faa2c671b07264cfd5e2406d6f5745eba5", "MIT"),
    "langgenius/dify": ("fe362b76eb74023b5cbc5374dd74b17e13fc320f", "Apache-2.0"),
    "larksuite/cli": ("c1a2a8afdbabd612be2294feb862a0f8277203f4", "MIT"),
    "launchdarkly/agent-skills": ("e369180d1330b967043b2e742c57647cd2fd8a46", "Apache-2.0"),
    "makenotion/skills": ("10e976aa591995fd60c75ef13beba1a8aa827fcc", "MIT"),
    "marswaveai/skills": ("038a3e19a6f22a32532db28ea99360e83a6fe0a8", "MIT"),
    "microsoft/skills": ("a50fc3f32c922763fef923d8ce4623fd5badbf73", "MIT"),
    "mongodb/agent-skills": ("8ac2ad547e92e29c2c4e4ceb692088a214e14967", "Apache-2.0"),
    "openai/skills": ("49f948faa9258a0c61caceaf225e179651397431", "stated in each skill"),
    "posit-dev/skills": ("2cacc6651c71834cdfa2055be63642c743669c2a", "MIT"),
    "redis/agent-skills": ("74708dab4b3f81a9845803c3f642a4f7d443af69", "MIT"),
    "remotion-dev/skills": ("82b4a2d87e24bab5384976b91a8aa2ed3da4162a", "Remotion License"),
    "sanity-io/agent-toolkit": ("535d0f7f665131857b25ade4747bb648e00355b3", "MIT"),
    "slidevjs/slidev": ("57995a7fab3b67df632154fa31133a716317d9ee", "MIT"),
    "stripe/ai": ("335fe82ee80360ef58431ed621446dcc5ecad105", "MIT"),
    "supabase/agent-skills": ("c9be0e931b7930f7d02126d04774d904c381e7d7", "MIT"),
    "vercel-labs/agent-browser": ("e461e8e92fc8b90d1952259f52b0351045ee6594", "Apache-2.0"),
    "vercel-labs/agent-skills": ("18e8440f8e9eebe072fe1617bf19af957e942a97", "MIT"),
    "wandb/skills": ("064b014443828a75dd52f90f441e7731d3519252", "Apache-2.0"),
    "wpsnote/wpsnote-skills": ("f67bd6aeb678ce23ebee18d05d22649ae2483c78", "MIT"),
}


OUTSIDE = re.compile(r"(?:\.\./)+[^\s)>`\"'#\]]+")  # a path that leaves the folder of a skill

# ------------------------------------------------------------------------------------------------ data


class Skill(NamedTuple):
    name: str  # owner/repository/folder
    place: str  # the folder, from the root of the repository; "" for a repository that is one skill
    text: str  # the contents of SKILL.md

    @property
    def folder(self) -> str:
        return posixpath.basename(self.name)

    def below(self, root: Path) -> Path:
        return root.joinpath(*self.name.split("/")[:2], self.place)


Files = dict[str, "bytes | str | None"]  # path: the contents, the target of a link, or nothing for a folder


def git(folder: Path, *args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(folder), "-c", "gc.auto=0", *args], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def repository(folder: Path, name: str, commit: str) -> Path:
    """A clone that holds one commit with its folders, but not the contents of the files."""
    if not (folder / "complete").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git(folder, "init", "-q", "--bare")
        git(folder, "config", "remote.origin.promisor", "true")
        git(folder, "config", "remote.origin.partialclonefilter", "blob:none")
        git(folder, "config", "remote.origin.url", f"https://github.com/{name}")
        git(folder, "fetch", "-q", "--depth", "1", "--no-tags", "--filter=blob:none", "origin", commit)
        (folder / "complete").touch()
    return folder


def read_objects(folder: Path, wanted: list[str]) -> dict[str, bytes]:
    """The contents of git objects by id."""
    out = git(folder, "cat-file", "--batch", data="".join(f"{oid}\n" for oid in wanted).encode())
    found, at = {}, 0
    for oid in wanted:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[-1])
        found[oid] = out[end + 1:end + 1 + size]
        at = end + 1 + size + 1
    return found


def load(cache: Path) -> tuple[list[Skill], dict[str, Files], dict]:
    """The skills, and for each repository the files to lay out. A skill is a folder with a SKILL.md; the same
    contents in a folder of the same name count once. Only SKILL.md, evals/evals.json and links are downloaded; all
    other files are laid out empty, because only their names matter here."""
    skills: list[Skill] = []
    layout: dict[str, Files] = {}
    seen: set[tuple[str, str]] = set()
    counts = {"repositories": len(REPOSITORIES), "folders with a SKILL.md": 0, "different skills": 0, "of these, with evals/evals.json": 0}
    for name, (commit, _) in REPOSITORIES.items():
        folder = repository(cache / name.replace("/", "__"), name, commit)
        trees, blobs, links = {"": git(folder, "rev-parse", f"{commit}^{{tree}}").decode().strip()}, {}, set()
        for row in filter(None, git(folder, "ls-tree", "-r", "-t", "-z", commit).decode("utf-8", "replace").split("\0")):
            (mode, kind, oid), path = row.split("\t", 1)[0].split(), row.split("\t", 1)[1]
            {"tree": trees, "blob": blobs}.get(kind, {})[path] = oid
            if mode == "120000":
                links.add(path)
        places = sorted(posixpath.dirname(path) for path in blobs if posixpath.basename(path) == "SKILL.md" and path not in links)
        own = []
        for place in places:
            if (key := (trees[place], posixpath.basename(place or name))) not in seen:
                seen.add(key)
                own.append(place)
        inside = {path for path in blobs if parents(path, set(places))}
        wanted = {path: blobs[path] for path in inside if path in links}
        wanted |= {path: blobs[path] for place in own for path in map(partial(posixpath.join, place), ("SKILL.md", "evals/evals.json"))
                   if path in inside and path not in links}
        if not (folder / "files").exists():
            git(folder, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head",
                "--filter=blob:none", "--stdin", "origin", data="".join(f"{oid}\n" for oid in sorted(set(wanted.values()))).encode())
            (folder / "files").touch()
        contents = read_objects(folder, sorted(set(wanted.values())))
        files: Files = {path: contents[wanted[path]].decode() if path in links else contents[wanted[path]] if path in wanted else b""
                        for path in inside}
        beside = {posixpath.join(posixpath.dirname(path), str(files[path])) for path in inside & links}
        for place in own:
            text = contents[wanted[posixpath.join(place, "SKILL.md")]].decode("utf-8", "replace")
            skills.append(Skill(posixpath.join(name, place).rstrip("/"), place, text))
            beside |= {posixpath.join(place, unquote(path)) for path in OUTSIDE.findall(text)}
            counts["of these, with evals/evals.json"] += posixpath.join(place, "evals/evals.json") in inside
        for path in map(posixpath.normpath, beside):  # what links and texts name outside the folders of the skills
            if path in trees:
                files.setdefault(path, None)
                files |= {other: b"" for other in blobs if other.startswith(path + "/") and other not in files}
            elif path in blobs:
                files.setdefault(path, b"")
        layout[name] = files
        counts["folders with a SKILL.md"] += len(places)
    counts["different skills"] = len(skills)
    return skills, layout, counts


def parents(path: str, places: set[str]) -> list[str]:
    """The folders of skills that a path lies in."""
    parts = path.split("/")
    return [place for at in range(len(parts)) if (place := "/".join(parts[:at])) in places]


def lay_out(root: Path, layout: dict[str, Files]) -> None:
    for name, files in layout.items():
        base = root / name
        (base / ".git").mkdir(parents=True)  # the skills lie in a repository
        for path, content in files.items():
            (base / path if content is None else (base / path).parent).mkdir(parents=True, exist_ok=True)
            if isinstance(content, str):
                os.symlink(content, base / path)
            elif content is not None:
                (base / path).write_bytes(content)


def half(name: str) -> str:
    return "development" if hashlib.sha256(name.encode()).digest()[0] % 2 == 0 else "held out"


# ------------------------------------------------------------------------------------------------ the specification
#
# This part knows nothing of the two validators. It applies the rules of docs/specification.mdx one by one to what a
# general YAML parser (PyYAML) reads.

FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
BODY = "no Markdown content after the front matter"
NOT_TEXT = "a number, date, boolean or nothing in metadata, where text is asked for"
COMMAS = "commas between the allowed tools, where spaces are asked for"
OPEN = {BODY, NOT_TEXT, COMMAS}  # clients differ on these, so they do not decide whether a skill breaks the specification


class UniqueKeys(yaml.SafeLoader):
    """PyYAML takes the last of two equal keys; YAML forbids them."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        names = [self.construct_object(key, deep=True) for key, _ in node.value]
        if len({str(name) for name in names}) != len(names):
            raise yaml.YAMLError("a key stands there twice")
        return super().construct_mapping(node, deep)


def broken_rules(folder: str, text: str | None) -> set[str]:
    """The rules of the specification that a skill breaks, from the name of its folder and the text of its SKILL.md."""
    if text is None:
        return {"no SKILL.md"}
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    end = next((at for at, line in enumerate(lines) if at and line.rstrip() == "---"), None)
    if lines[0].rstrip() != "---" or end is None:
        return {"no front matter between two --- lines"}
    try:
        data = yaml.load("\n".join(lines[1:end]), UniqueKeys)  # a safe loader
    except yaml.YAMLError:
        data = None
    if not isinstance(data, dict):
        return {"front matter that is not YAML"}
    broken = set()
    if set(data) - FIELDS:
        broken.add("a field that the specification does not know")
    name = data.get("name")
    if not isinstance(name, str) or not name:
        broken.add("no name")
    else:
        for rule, holds in {
            "a name of more than 64 characters": len(name) <= 64,
            "a name with an uppercase letter": name == name.lower(),
            "a name that starts or ends with a hyphen": name.strip("-") == name,
            "a name with two hyphens in a row": "--" not in name,
            "a name with other characters than letters, digits and hyphens": all(c.isalnum() or c == "-" for c in name),
            "a name that is not the name of the folder": unicodedata.normalize("NFKC", name) == unicodedata.normalize("NFKC", folder),
        }.items():
            if not holds:
                broken.add(rule)
    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        broken.add("no description")
    elif len(description.strip()) > 1024:
        broken.add("a description of more than 1,024 characters")
    if "compatibility" in data and not (isinstance(data["compatibility"], str) and 1 <= len(data["compatibility"].strip()) <= 500):
        broken.add("compatibility that is not a text of 1 to 500 characters")
    if "license" in data and not isinstance(data["license"], str):
        broken.add("license that is not text")
    tools = data.get("allowed-tools")
    if "allowed-tools" in data and not isinstance(tools, str):
        broken.add("allowed-tools that is not one text")
    elif tools and "," in re.sub(r"\([^()]*\)", "", tools):
        broken.add(COMMAS)
    if "metadata" in data:
        metadata = data["metadata"]
        if not isinstance(metadata, dict):
            broken.add("metadata that is not a mapping")
        else:
            if any(isinstance(value, (list, dict)) for value in metadata.values()):
                broken.add("a list or a mapping inside metadata")
            if any(not isinstance(value, (str, list, dict)) for value in metadata.values()):
                broken.add(NOT_TEXT)
    if not "".join(lines[end + 1:]).strip():
        broken.add(BODY)
    return broken


# ------------------------------------------------------------------------------------------------ one rule at a time


@dataclass(frozen=True)
class Draft:
    """A skill as its folder name, its fields as (key, text of the lines) and its body."""

    folder: str
    fields: tuple[tuple[str, str], ...]
    body: str

    def text(self) -> str:
        return "---\n" + "".join(lines for _, lines in self.fields) + "---\n" + self.body

    def put(self, key: str, lines: str) -> Draft:
        """The same skill with other lines for a field, or with that field added."""
        fields = tuple((name, lines if name == key else own) for name, own in self.fields)
        return replace(self, fields=fields if key in dict(self.fields) else (*fields, (key, lines)))

    def without(self, key: str) -> Draft:
        return replace(self, fields=tuple(field for field in self.fields if field[0] != key))

    def named(self, name: str) -> Draft:
        """The same skill under another name, with the folder renamed too."""
        return replace(self.put("name", f"name: {name}\n"), folder=name)


def draft(folder: str, text: str) -> Draft:
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    end = next(at for at, line in enumerate(lines) if at and line.rstrip() == "---")
    fields: list[tuple[str, str]] = []
    for line in lines[1:end]:
        key = re.match(r"([\w-]+):", line)
        if key:
            fields.append((key[1], line + "\n"))
        elif fields:
            fields[-1] = (fields[-1][0], fields[-1][1] + line + "\n")
    return Draft(folder, tuple(fields), "\n".join(lines[end + 1:]))


SENTENCE = "Reads invoices and lists what is missing. Use when the user asks to check an invoice."


def words(size: int) -> str:
    """A text of exactly so many characters."""
    text = (SENTENCE + " ") * (size // len(SENTENCE) + 1)
    return text[:size - 1].rstrip().ljust(size - 1, "x") + "."


# What is done to a skill, and the rule that it breaks.
BREAK: dict[str, tuple[str, Callable[[Draft], Draft | str | None]]] = {
    "name of 65 characters": ("a name of more than 64 characters", lambda s: s.named("a" * 65)),
    "uppercase letter in the name": ("a name with an uppercase letter", lambda s: s.named(s.folder.capitalize() if s.folder[0].isalpha() else s.folder + "-X")),
    "name starts with a hyphen": ("a name that starts or ends with a hyphen", lambda s: s.named("-" + s.folder[:60])),
    "name ends with a hyphen": ("a name that starts or ends with a hyphen", lambda s: s.named(s.folder[:60] + "x-")),
    "two hyphens in a row in the name": ("a name with two hyphens in a row", lambda s: s.named(s.folder[:55] + "x--copy")),
    "underscore in the name": ("a name with other characters than letters, digits and hyphens", lambda s: s.named(s.folder[:55] + "_copy")),
    "folder with another name": ("a name that is not the name of the folder", lambda s: replace(s, folder=s.folder + "-copy")),
    "no name": ("no name", lambda s: s.without("name")),
    "empty name": ("no name", lambda s: s.put("name", 'name: ""\n')),
    "no description": ("no description", lambda s: s.without("description")),
    "empty description": ("no description", lambda s: s.put("description", 'description: ""\n')),
    "description of 1,025 characters": ("a description of more than 1,024 characters", lambda s: s.put("description", f'description: "{words(1025)}"\n')),
    "empty compatibility": ("compatibility that is not a text of 1 to 500 characters", lambda s: s.put("compatibility", 'compatibility: ""\n')),
    "compatibility of 501 characters": ("compatibility that is not a text of 1 to 500 characters", lambda s: s.put("compatibility", f'compatibility: "{words(501)}"\n')),
    "compatibility as a list": ("compatibility that is not a text of 1 to 500 characters", lambda s: s.put("compatibility", "compatibility:\n  - git\n  - docker\n")),
    "metadata as a text": ("metadata that is not a mapping", lambda s: s.put("metadata", "metadata: internal\n")),
    "a list inside metadata": ("a list or a mapping inside metadata", lambda s: s.put("metadata", "metadata:\n  author: example\n  tags:\n    - invoices\n    - finance\n")),
    "a mapping inside metadata": ("a list or a mapping inside metadata", lambda s: s.put("metadata", "metadata:\n  owner:\n    team: finance\n")),
    "allowed-tools as a list": ("allowed-tools that is not one text", lambda s: s.put("allowed-tools", "allowed-tools:\n  - Read\n  - Bash\n")),
    "unknown field": ("a field that the specification does not know", lambda s: s.put("version", 'version: "1.0"\n')),
    "field twice": ("front matter that is not YAML", lambda s: replace(s, fields=(*s.fields, ("description", f"description: {SENTENCE}\n")))),
    "unquoted colon in the description": ("front matter that is not YAML", lambda s: s.put("description", "description: Checks invoices. Use when: the user asks to check an invoice.\n")),
    "quote that is not closed": ("front matter that is not YAML", lambda s: s.put("description", f'description: "{SENTENCE}\n')),
    "tab instead of spaces": ("front matter that is not YAML", lambda s: s.put("metadata", "metadata:\n\tauthor: example\n")),
    "no front matter": ("no front matter between two --- lines", lambda s: s.body.lstrip().removeprefix("---")),
    "front matter without its last ---": ("no front matter between two --- lines", lambda s: s.text().replace("\n---", "\n")),
    "no SKILL.md": ("no SKILL.md", lambda s: None),
}

# What the specification allows, so that no validator should report it.
KEEP: dict[str, Callable[[Draft], Draft | str]] = {
    "name of 64 characters": lambda s: s.named("a" * 64),
    "name of one character": lambda s: s.named("a"),
    "name that starts with a digit": lambda s: s.named(("3d-" + s.folder[:50]).rstrip("-")),
    "description of 1,024 characters": lambda s: s.put("description", f'description: "{words(1024)}"\n'),
    "compatibility of 500 characters": lambda s: s.put("compatibility", f'compatibility: "{words(500)}"\n'),
    "description in double quotes": lambda s: s.put("description", f'description: "{SENTENCE} Say \\"check it\\"."\n'),
    "description in single quotes": lambda s: s.put("description", f"description: '{SENTENCE} Don''t guess: ask.'\n"),
    "description as a folded block": lambda s: s.put("description", "description: >-\n  Reads invoices and lists what is missing.\n  Use when: the user asks to check an invoice.\n"),
    "description as a literal block": lambda s: s.put("description", "description: |\n  Reads invoices and lists what is missing.\n\n  Use when the user asks to check an invoice.\n"),
    "description over several lines": lambda s: s.put("description", "description: Reads invoices and lists what is missing.\n  Use when the user asks to check an invoice.\n"),
    "description that starts on the next line": lambda s: s.put("description", "description:\n  Reads invoices and lists what is missing.\n  Use when the user asks to check an invoice.\n"),
    "--- inside the description": lambda s: s.put("description", f"description: Draws a line --- like this one. {SENTENCE}\n"),
    "comments and empty lines between the fields": lambda s: replace(s, fields=(("", "# who wrote it: finance\n\n"), *s.fields)),
    "fields in another order": lambda s: replace(s, fields=s.fields[::-1]),
    "all optional fields": lambda s: s.put("license", "license: Apache-2.0\n").put("compatibility", "compatibility: Requires git\n").put(
        "metadata", 'metadata:\n  author: example\n  version: "1.0"\n').put("allowed-tools", "allowed-tools: Bash(git:*) Read\n"),
    "metadata keys with other characters": lambda s: s.put("metadata", 'metadata:\n  "short name": example\n  example.com/team: finance\n  review date: spring\n'),
    "metadata written with braces": lambda s: s.put("metadata", 'metadata: {author: example, version: "1.0"}\n'),
    "Windows line ends": lambda s: s.text().replace("\n", "\r\n"),
    "--- between two parts of the text": lambda s: replace(s, body=s.body.rstrip() + "\n\n---\n\nMore.\n"),
}

# What can be read both ways: the rule stands in the specification, but clients accept it.
UNCLEAR: dict[str, Callable[[Draft], Draft | str]] = {
    "nothing after the front matter": lambda s: replace(s, body=""),
    "a number as a value of metadata": lambda s: s.put("metadata", "metadata:\n  version: 1.0\n"),
    "commas between the allowed tools": lambda s: s.put("allowed-tools", "allowed-tools: Read, Grep\n"),
}


# ------------------------------------------------------------------------------------------------ both tools

REFERENCE, OURS = "reference tool", "brillQ Playbook"
TOOLS = (REFERENCE, OURS)
AGENTS = "agents with and without the skills of this package"
RULES = {  # the findings of brillQ Playbook that are about a rule of the specification; the others go beyond it
    "missing-skill-md", "encoding", "front-matter", "unknown-field", "name-missing", "name-too-long", "name-case",
    "name-hyphen", "name-hyphens", "name-characters", "name-folder", "description-missing", "description-too-long",
    "compatibility", "metadata", "license", "allowed-tools", "empty-body"}
PATHS = {  # findings about paths that lead nowhere or out of the folder, and what README.md calls them
    "error: path-outside": "links out of the folder where nothing is", "error: missing-file": "links to files that are missing",
    "error: symlink-outside": "symbolic links out of the repository", "error: absolute-path": "absolute paths",
    "warning: missing-file": "files that are mentioned and missing", "warning: symlink-outside": "symbolic links out of the folder",
    "note: missing-file": "paths in code that are not in the folder"}
BROKEN_LINKS = {"error: path-outside", "error: missing-file"}


def check(job: tuple[str, Path]) -> dict:
    """What both tools say about one folder. A crash of the reference tool counts as a report."""
    name, folder = job
    try:
        reports = validate(folder)
    except Exception as error:
        reports = [f"stopped with {type(error).__name__}"]
    found = [{**issue.to_dict(), "level": issue.level.replace("info", "note")} for issue in validate_skill(folder).issues
             if issue.level != "info" or issue.code == "missing-file"]
    return {"name": name, REFERENCE: reports,
            OURS: [issue for issue in found if issue["level"] == "error" and issue["code"] in RULES],
            "beyond": [issue for issue in found if issue["level"] != "error" or issue["code"] not in RULES]}


def draw(names: Iterable[str], size: int) -> list[str]:
    """A random sample that is the same in every run."""
    return sorted(names, key=lambda name: hashlib.sha256(name.encode()).hexdigest())[:size]


def changed(skills: list[Skill], root: Path) -> list[tuple[str, Path]]:
    """Write every skill once for each entry of BREAK, KEEP and UNCLEAR, and check that the entry does what it says."""
    jobs = []
    for skill in skills:
        own = draft(skill.folder, skill.text)
        if broken_rules(own.folder, own.text()):
            raise ValueError(f"{skill.name} does not stay as it is")
        changes = {**{what: change for what, (_, change) in BREAK.items()}, **KEEP, **UNCLEAR}
        for what, change in changes.items():
            made = change(own)
            folder, text = (made.folder, made.text()) if isinstance(made, Draft) else (own.folder, made)
            broken = broken_rules(folder, text)
            if not (broken == {BREAK[what][0]} if what in BREAK else not broken - OPEN if what in UNCLEAR else not broken):
                raise ValueError(f"{what}, {skill.name}: breaks {sorted(broken)}")
            target = root / str(len(jobs)) / folder
            target.mkdir(parents=True)
            if text is not None:
                (target / "SKILL.md").write_bytes(text.encode())
            jobs.append((what, target))
    return jobs


# ------------------------------------------------------------------------------------------------ figures


def wilson(hits: int, total: int) -> str:
    """A share with its 95% confidence interval."""
    if not total:
        return "none"
    z = 1.959964
    share = hits / total
    middle = (share + z * z / (2 * total)) / (1 + z * z / total)
    margin = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return f"{100 * share:.1f}% ({100 * max(0.0, middle - margin):.1f}-{100 * min(1.0, middle + margin):.1f})"


def agreement(rows: list[dict], broken: dict[str, set[str]]) -> dict:
    """Both tools against the plain reading of the specification."""
    wrong = [row for row in rows if broken[row["name"]] - OPEN]
    right = [row for row in rows if not broken[row["name"]] - OPEN]
    rules = collections.Counter(rule for row in rows for rule in broken[row["name"]])
    alone = {rule: [row for row in wrong if broken[row["name"]] - OPEN == {rule}] for rule in rules}
    return {
        "skills": len(rows), "break a rule": len(wrong), "share that breaks a rule": wilson(len(wrong), len(rows)),
        **{tool: {"reports": sum(bool(row[tool]) for row in wrong), "share": wilson(sum(bool(row[tool]) for row in wrong), len(wrong)),
                  "misses": sum(not row[tool] for row in wrong), "false reports": sum(bool(row[tool]) for row in right)} for tool in TOOLS},
        "both report": sum(all(row[tool] for tool in TOOLS) for row in rows),
        "only the reference tool reports": sum(bool(row[REFERENCE]) and not row[OURS] for row in rows),
        "only brillQ Playbook reports": sum(bool(row[OURS]) and not row[REFERENCE] for row in rows),
        "neither reports": sum(not any(row[tool] for tool in TOOLS) for row in rows),
        "rules": {rule: {"skills": number, "skills that break only this rule": len(alone[rule]),
                         **{tool: sum(bool(row[tool]) for row in alone[rule]) for tool in TOOLS}}
                  for rule, number in sorted(rules.items(), key=lambda item: (-item[1], item[0])) if rule not in OPEN},
        "can be read both ways": {rule: rules[rule] for rule in sorted(OPEN)},
    }


def one_rule_at_a_time(rows: list[dict], skills: int) -> dict:
    counts = {what: {tool: sum(bool(row[tool]) for row in rows if row["name"] == what) for tool in TOOLS} for what in (*BREAK, *KEEP, *UNCLEAR)}
    for what in UNCLEAR:
        counts[what]["brillQ Playbook, as a warning"] = sum(bool(row["beyond"]) and not row[OURS] for row in rows if row["name"] == what)
    return {
        "skills": skills,
        "ways to break a rule": len(BREAK), **{f"always found by {tool}": sum(counts[what][tool] == skills for what in BREAK) for tool in TOOLS},
        "changes that the specification allows": len(KEEP), **{f"never reported by {tool}": sum(not counts[what][tool] for what in KEEP) for tool in TOOLS},
        "found, of the skills changed in this way": {what: counts[what] for what in BREAK},
        "reported although allowed": {what: counts[what] for what in KEEP if any(counts[what].values())},
        "can be read both ways": {what: counts[what] for what in UNCLEAR},
    }


def beyond(rows: list[dict]) -> dict:
    """What brillQ Playbook reports besides the rules, as numbers of findings and of skills."""
    kinds: dict[str, list[str]] = {}
    for row in rows:
        for issue in row["beyond"]:
            kinds.setdefault(kind(issue), []).append(row["name"])
    return {
        "skills": len(rows),
        "skills without any error or warning": sum(not row[OURS] and all(issue["level"] == "note" for issue in row["beyond"]) for row in rows),
        "skills with a broken link": len({name for title in BROKEN_LINKS & set(kinds) for name in kinds[title]}),
        **{title: {"findings": len(names), "skills": len(set(names))} for title, names in sorted(kinds.items())}}


def kind(issue: dict) -> str:
    return f"{issue['level']}: {issue['code']}"


def held_out(rows: list[dict], kinds: Container[str] | None = None) -> dict[str, dict]:
    """The findings of the held-out half that go beyond the rules, the first of each kind in each skill:
    those of the kinds asked for, or else all errors and warnings."""
    found: dict[str, dict] = {}
    for row in rows:
        for issue in sorted(row["beyond"], key=lambda issue: issue["line"] or 0):
            if half(row["name"]) == "held out" and (kind(issue) in kinds if kinds else issue["level"] != "note"):
                found.setdefault(f"{row['name']}, {kind(issue)}", issue)
    return found


def by_hand(rows: list[dict]) -> dict:
    """The verdicts in read_by_hand.json: on a sample of the errors and warnings, and on every finding about a path."""
    notes = json.loads((HERE / "read_by_hand.json").read_text(encoding="utf-8"))

    def tally(verdicts: dict[str, str], names: Iterable[str]) -> dict:
        counts = collections.Counter(verdicts[name].split(":")[0] if name in verdicts else "not read" for name in names)
        read = counts.total() - counts["not read"]
        return {"read": read, **dict(sorted(counts.items())), "share that is true": wilson(counts["true"], read)}

    found, paths = held_out(rows), held_out(rows, PATHS)
    summary = {"a sample of all errors and warnings": {"findings": len(found), **tally(notes["errors and warnings"], draw(found, SAMPLE))}}
    for code, title in PATHS.items():
        if own := [name for name in paths if name.endswith(f", {code}")]:
            summary[title] = {"findings": len(own), **tally(notes["paths"], own)}
    for earlier, verdicts in notes.items():
        if earlier.startswith("errors and warnings of the library at commit "):
            summary[f"a sample of all {earlier}"] = tally(verdicts, verdicts)
    return summary


def collect(rows: list[dict], variants: list[dict], own: list[dict], broken: dict[str, set[str]], counts: dict) -> dict:
    return {
        "question": "Does brillq-playbook validate find what breaks the Agent Skills specification, and is what it reports beyond the specification true?",
        "sources": [
            {"name": "Agent Skills specification, and skills-ref 0.1.1, the reference tool", "url": "https://github.com/agentskills/agentskills",
             "commit": "83021e2be457a9b6679148719c1f6074f0ad975e", "licence": "Apache-2.0 (code), CC-BY-4.0 (text)"},
            {"name": "awesome-agent-skills, the list that names the repositories", "url": "https://github.com/libukai/awesome-agent-skills",
             "commit": "3159af9b36eda650e6e4e7ac7ff8bd59f24f4983", "licence": "Apache-2.0"},
            *({"name": name, "url": f"https://github.com/{name}", "commit": commit, "licence": licence} for name, (commit, licence) in REPOSITORIES.items()),
        ],
        "data": counts,
        "public skills": agreement(rows, broken),
        "one rule at a time": one_rule_at_a_time(variants, BASE),
        "beyond the specification": {part: beyond([row for row in rows if part in (half(row["name"]), "all")]) for part in ("held out", "development", "all")},
        "held-out findings read by hand": by_hand(rows),
        "the skills of this package": {"skills": len(own), **{f"reported by {tool}": sum(bool(row[tool]) for row in own) for tool in TOOLS}},
        **({AGENTS: effect.figures()} if (HERE / "agents.csv").is_file() else {}),
    }


def differences(old: object, new: object, where: str = "") -> list[str]:
    if isinstance(old, dict) and isinstance(new, dict):
        return [line for key in dict.fromkeys([*old, *new])
                for line in differences(old.get(key), new.get(key), f"{where} > {key}" if where else str(key))]
    return [] if old == new else [f"{where}: stored {old!r}, measured {new!r}"]


def report(results: dict) -> str:
    skills, single, beside = results["public skills"], results["one rule at a time"], results["beyond the specification"]
    parts = [table([
        [f"{skills['skills']} public skills", *TOOLS],
        [f"break a rule: {skills['break a rule']}, reported", *(skills[tool]["reports"] for tool in TOOLS)],
        ["    missed", *(skills[tool]["misses"] for tool in TOOLS)],
        [f"break no rule: {skills['skills'] - skills['break a rule']}, reported", *(skills[tool]["false reports"] for tool in TOOLS)]])]
    parts.append(table([["rule, and skills that break it", "skills", "only this", *TOOLS], *(
        [rule, own["skills"], own["skills that break only this rule"], *(own[tool] for tool in TOOLS)] for rule, own in skills["rules"].items())]))
    parts.append(table([[f"one rule broken at a time, {single['skills']} skills", *TOOLS], *(
        [what, *(own[tool] for tool in TOOLS)] for what, own in single["found, of the skills changed in this way"].items())]))
    parts.append(table([[f"allowed: {single['changes that the specification allows']} changes; reported", *TOOLS], *(
        [what, *(own[tool] for tool in TOOLS)] for what, own in (single["reported although allowed"] or {"none": dict.fromkeys(TOOLS, 0)}).items())]))
    parts.append(table([["can be read both ways", *TOOLS, "as a warning"], *(
        [what, *own.values()] for what, own in single["can be read both ways"].items())]))
    parts.append(table([["beyond the specification, skills", *beside], *(
        [title, *(beside[part].get(title, {"skills": 0})["skills"] for part in beside)] for title in beside["all"] if ":" in title)]))
    parts.append(table([["held-out findings read by hand", "findings", "read", "true", "share"], *(
        [title, own.get("findings", "-"), own["read"], own.get("true", 0), own["share that is true"]] for title, own in results["held-out findings read by hand"].items())]))
    parts.append("the skills of this package: " + "; ".join(f"{key}: {value}" for key, value in results["the skills of this package"].items()))
    parts += map(table, effect.tables(results[AGENTS]) if AGENTS in results else [])
    return "\n\n".join(parts)


def show(skills: list[Skill], rows: list[dict], broken: dict[str, set[str]], name: str) -> int:
    """Print what the plain reading and both tools say about one skill."""
    for skill, row in zip(skills, rows, strict=True):
        if skill.name == name:
            lines = skill.text.split("\n")
            print(f"{name}, {half(name)} half\nplain reading: {'; '.join(sorted(broken[name])) or 'no rule broken'}\n{REFERENCE}: {'; '.join(row[REFERENCE]) or 'valid'}")
            for issue in (*row[OURS], *row["beyond"]):
                quote = f"\n    > {lines[issue['line'] - 1].strip()[:300]}" if issue["line"] and issue["file"] == "SKILL.md" else ""
                print(f"{OURS}: {issue['level']} {issue['code']}, {issue['file']} line {issue['line'] or '-'}: {issue['message']}{quote}")
            return 0
    print(f"there is no skill {name!r}; a name is a repository and a folder, such as 'anthropics/skills/skills/pdf'")
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="measure again and compare with results.json")
    parser.add_argument("--cache", type=Path, default=HERE / ".cache", help="folder for the downloads")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="processes to use")
    parser.add_argument("--show", metavar="NAME", help="print what is found in one skill")
    args = parser.parse_args()
    skills, layout, counts = load(args.cache)
    broken = {skill.name: broken_rules(skill.folder, skill.text) for skill in skills}
    with tempfile.TemporaryDirectory(prefix="brillq-") as folder, multiprocessing.Pool(args.jobs) as pool:
        root = Path(folder).resolve()
        lay_out(root, layout)
        rows = pool.map(check, [(skill.name, skill.below(root)) for skill in skills], chunksize=16)
        for row in rows:
            for issue in row["beyond"]:
                issue["message"] = issue["message"].replace(str(root), "")
        if args.show:
            return show(skills, rows, broken, args.show)
        clean = {row["name"] for row in rows if not row[REFERENCE] and not row[OURS] and not broken[row["name"]]}
        base = set(draw(clean, BASE))
        variants = pool.map(check, changed([skill for skill in skills if skill.name in base], root / "changed"), chunksize=32)
        own = pool.map(check, [(path.name, path) for path in sorted((HERE.parent / "skills").iterdir()) if path.is_dir()])
    results = collect(rows, variants, own, broken, counts)
    print(report(results))
    stored = HERE / "results.json"
    if args.check:
        changes = differences(json.loads(stored.read_text(encoding="utf-8")), results)
        print("\nThe figures are those in results.json." if not changes else
              "\nThe figures differ from results.json:\n" + "\n".join(changes))
        return 1 if changes else 0
    stored.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nwritten to {stored}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
