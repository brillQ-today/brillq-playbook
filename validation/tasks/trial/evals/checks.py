import json
from pathlib import Path

from summary import summary


def run(name, side, number, tokens=None, **passed):
    folder = Path("results", f"eval-{name}", side, f"run-{number}")
    folder.mkdir(parents=True)
    (folder / "grading.json").write_text(json.dumps({"assertion_results": [{"text": text, "passed": value} for text, value in passed.items()]}))
    if tokens:
        (folder / "timing.json").write_text(json.dumps({"total_tokens": tokens, "duration_ms": 1000}))


def check_the_pass_rates():
    """The pass rate is the mean over the runs, and the difference is right."""
    run("a", "with_skill", 1, x=True, y=True)
    run("a", "with_skill", 2, x=True, y=False)
    run("b", "with_skill", 1, z=False)
    run("a", "without_skill", 1, x=False, y=True)
    result = summary("results")
    assert result["with_skill"]["runs"] == 3 and abs(result["with_skill"]["pass_rate"] - 0.5) < 1e-9, result
    assert abs(result["without_skill"]["pass_rate"] - 0.5) < 1e-9 and abs(result["difference"]) < 1e-9


def check_the_tokens():
    """Runs without a timing are left out of the mean of the tokens."""
    run("a", "with_skill", 1, 1000, x=True)
    run("a", "with_skill", 2, 3000, x=True)
    run("a", "with_skill", 3, x=True)
    run("a", "without_skill", 1, x=True)
    result = summary("results")
    assert result["with_skill"]["tokens"] == 2000 and result["without_skill"]["tokens"] is None, result


def check_which_assertions_tell_something():
    """Assertions that pass only with the instructions, and those that always pass, are named with their test."""
    for number in (1, 2):
        run("b", "with_skill", number, one=True, two=True, three=number == 1)
        run("b", "without_skill", number, one=False, two=True, three=False)
    run("a", "with_skill", 1, one=True)
    run("a", "without_skill", 1, one=False)
    result = summary("results")
    assert (result["helps"], result["says_nothing"]) == (["a: one", "b: one"], ["b: two"]), result


def check_files_that_cannot_be_read():
    """A grading that cannot be read is named, and the rest is counted."""
    run("a", "with_skill", 1, x=True)
    run("a", "without_skill", 1, x=False)
    run("a", "without_skill", 2, x=True)
    Path("results/eval-a/without_skill/run-2/grading.json").write_text("{\"assertion_results\": [")
    result = summary("results")
    assert result["unreadable"] == ["eval-a/without_skill/run-2/grading.json"] and result["difference"] == 1, result
