"""The picture and the report of this library, drawn from ordinary, empty, large and hostile data."""

import json

from test_report import EVIL, check

from brillq_playbook import bundled, validate, visual
from brillq_playbook.cli import main
from brillq_playbook.demo import BROKEN


def both(reports):
    stage, html = visual.draw(reports), visual.html(reports)
    check(stage, html)
    return stage.svg("light"), html


def skill(folder, text):
    folder.mkdir()
    (folder / "SKILL.md").write_text(text, encoding="utf-8")
    return validate([folder])


def test_the_bundled_skills_are_on_the_shelf():
    picture, html = both(validate([bundled()[0].path.parent]))
    assert "10 skills" in picture and "ready to use" in picture and "brillq-agent-evals" in picture
    assert "brillq-agent-tracing" in html


def test_a_broken_skill_is_marked_line_by_line(tmp_path):
    picture, html = both(skill(tmp_path / "release-notes", BROKEN))
    assert "may never load" in picture and "name: Release_Notes" in picture and "no such field" in picture
    assert "SKILL.md:4" in html


def test_empty_and_hostile_skills(tmp_path):
    both(skill(tmp_path / "a", ""))
    both(skill(tmp_path / "b", "---\nname: " + EVIL.replace("\ud800", "") + "\n---\n"))


def test_validate_saves_the_report(tmp_path, capsys):
    skill(tmp_path / "s", BROKEN)
    assert main(["validate", str(tmp_path / "s"), "--json", "--report", str(tmp_path / "r.html")]) == 1
    json.loads(capsys.readouterr().out)
    assert "Release_Notes" in (tmp_path / "r.html").read_text(encoding="utf-8")
