"""The rules of the Agent Skills specification, applied one by one, and the ways in which run.py breaks them.

This file knows nothing of any validator. It follows docs/specification.mdx and reads with a general YAML parser, PyYAML.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, replace

import yaml

FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
UNKNOWN = "a field that the specification does not know"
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
        broken.add(UNKNOWN)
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
    "unknown field": (UNKNOWN, lambda s: s.put("version", 'version: "1.0"\n')),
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
