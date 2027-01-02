"""The Python examples of the README run as they are printed."""

import re
from pathlib import Path

from brillq_playbook import bundled

ROOT = Path(__file__).resolve().parent.parent


def blocks(name):
    """The Python code of a document, without the indentation of a list."""
    found = re.findall(r"(?ms)^( *)```python\n(.*?)^ *```", (ROOT / name).read_text(encoding="utf-8"))
    return [re.sub(rf"(?m)^{indent}", "", code) for indent, code in found]


def test_the_example_of_the_readme(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "path" / "to" / "skills" / "notes").mkdir(parents=True)
    (tmp_path / "path" / "to" / "skills" / "notes" / "SKILL.md").write_text("---\nname: other\ndescription: Keeps notes. Use when something has to be kept.\n---\n\nWrite it down.\n", encoding="utf-8")
    code, = blocks("README.md")
    exec(code, {})
    assert capsys.readouterr().out.startswith("other False [")
    assert {path.parent.name for path in (tmp_path / ".claude" / "skills").glob("*/SKILL.md")} == {skill.name for skill in bundled()}
