"""Long names, long rows of one sign and thousands of brackets: what is found is what stands there, and it comes soon."""

from __future__ import annotations

import importlib
import random
import re
import time
from pathlib import Path

import pytest

from brillq_playbook import consistency, validate_skill
from brillq_playbook.consistency import passages

module = importlib.import_module("brillq_playbook.validate")  # the name in the package is the function


def soon(work):
    """What ``work`` returns. Where a text could be read in many ways at once, this would take hours."""
    began = time.perf_counter()
    result = work()
    assert time.perf_counter() - began < 30
    return result


def skill(root: Path, body: str) -> Path:
    folder = root / "demo-skill"
    folder.mkdir(exist_ok=True)
    (folder / "SKILL.md").write_text(f"---\nname: demo-skill\ndescription: Checks invoices against orders. Use when invoices arrive.\n---\n\n{body}\n", encoding="utf-8")
    return folder


def told(root: Path, body: str) -> set[str]:
    return {issue.code for issue in soon(lambda: validate_skill(skill(root, body))).issues}


def test_a_long_absolute_path_is_soon_found_to_be_one(tmp_path):
    for path in ("/references/getting-started-with-the-skill.md", "/scripts/" + "a-long-name-" * 30 + "of-a-script.py", "/references/" + "deep/" * 70 + "notes.md"):
        assert "absolute-path" in told(tmp_path, f"Read [the guide]({path}) first.")
    for page in ("/docs/getting-started-with-the-product", "/docs/" + "a-long-name-" * 30, "/docs/" + "deep/" * 70):
        assert "absolute-path" not in told(tmp_path, f"Read [the guide]({page}) first.")


def test_a_name_fits_gaps_as_a_pattern_would_say():
    rng = random.Random(3)
    for _ in range(20_000):
        fixed = ["".join(rng.choice("ab.") for _ in range(rng.randrange(3))) for _ in range(rng.randrange(2, 7))]
        name = "".join(rng.choice("ab.") for _ in range(rng.randrange(9)))
        assert module._fits(name, fixed) is (re.fullmatch(".*".join(map(re.escape, fixed)), name) is not None), (name, fixed)


def test_what_a_script_imports_is_found_behind_blank_lines():
    text = "\n" * 50_000 + "from scripts import one\n\n\t import two\n  from three\nx = require('./four')\nexport { a } from './five'\n" + "\n \t" * 50_000 + "x"
    assert [found.strip() for found in soon(lambda: module.IMPORTS.findall(text))] == ["from scripts import one", "import two", "from three", "require('./four')", "from './five'"]


def test_a_heading_is_read_without_the_signs_around_it():
    for line, title in (("## Rules for tables ##", "Rules for tables"), ("## Rules #1 and #2", "Rules #1 and #2"), ("### Rules   ", "Rules"), ("## Rules\t#", "Rules"), ("## Rules#", "Rules")):
        assert [passage.under for passage in passages(f"{line}\n\nUse tabs.")] == [(title,)]
    assert soon(lambda: passages("# " + "# " * 30_000 + "x\n\nUse tabs."))[-1].text == "Use tabs."


def test_what_is_preferred_to_what():
    for text, one, other in (("use  tabs  over  spaces", "tabs", "spaces"), ("prefer a to b to c", "a", "b to c"), ("Choose the first one over it", "the first one", "it")):
        found = consistency.PREFERENCE.match(text)
        assert (found["one"], found["other"]) == (one, other)
    for text in ("prefer  over spaces", "use tabs", "pick over to", "use tabs over ", "prefer" + " " * 3_000 + "to" + " " * 3_000):
        assert soon(lambda text=text: consistency.PREFERENCE.match(text)) is None, text


@pytest.mark.parametrize("body", [
    "<!--" * 15_000, "<!-- never say " * 5_000 + "-->", "(" * 60_000, "Use tabs (" * 6_000, "Use tabs (when asked) " * 3_000, "\u201c" * 60_000, "\"" * 59_999, "-" * 60_000 + "x", "=" * 60_000 + "x",
    "Use" + " " * 60_000 + "tabs", "Use tabs" + " ." * 30_000, "| a (if b) " * 6_000 + "|", "*" * 60_000 + "a", "_" * 60_000 + "a", "`" * 59_999, "[" * 60_000, "[a](" * 15_000, "{a}" * 20_000 + ".py",
    "a." * 30_000 + "md", "scripts." * 7_500, "./" * 30_000, "$a" * 30_000, "<a" * 30_000, "never " * 10_000, "use a over " * 5_000, "#" * 60_000, "# " * 30_000, ">" * 60_000, "- " * 30_000 + "x",
    "a\n" * 30_000, "- a\n" * 15_000, "|\n" * 30_000, "```\n" * 15_001, "1. " * 20_000], ids=lambda body: ascii(re.sub(r"(.{1,30}?)\1{3,}", r"\1..", body, flags=re.S))[1:-1])
def test_a_body_of_one_sign_after_the_other_is_soon_checked(tmp_path, body):
    told(tmp_path, body)
