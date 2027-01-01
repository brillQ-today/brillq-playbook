"""What a grader wrote: marks, times and numbers of tokens are taken as they are or refused, never guessed."""

import json
import math
import random
import statistics
from pathlib import Path

import pytest

from brillq_playbook import collect, summarize
from brillq_playbook.benchmark import to_text
from brillq_playbook.cli import main


def save(folder: Path, grading=None, timing=None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (("grading.json", grading), ("timing.json", timing)):
        if data is not None:
            (folder / name).write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return folder


def marks(*passed, key="assertion_results", **more):
    return {key: [{"text": f"check {i}", "passed": value} for i, value in enumerate(passed, 1)], **more}


WRONG = [{"result": False}, {"result": True}, {}, [], [True], 0, 1, 0.5, "", "maybe", "n/a", "0", "not passed", "true-ish"]


@pytest.mark.parametrize("value", WRONG, ids=json.dumps)
def test_a_mark_that_is_neither_true_nor_false_is_refused(tmp_path, value, capsys):
    save(tmp_path / "eval-a" / "with_skill", marks(True, value))
    with pytest.raises(ValueError, match="is no mark") as error:
        collect(tmp_path)
    assert str(tmp_path / "eval-a" / "with_skill" / "grading.json") in str(error.value)
    assert '"check 2"' in str(error.value) and json.dumps(value) in str(error.value)
    assert main(["benchmark", str(tmp_path)]) == 2 and "true or false" in capsys.readouterr().err
    assert not (tmp_path / "benchmark.json").exists()


@pytest.mark.parametrize("value,expected", [(True, True), (False, False), ("true", True), ("False", False), (" PASS ", True), ("fail", False),
                                            ("passed", True), ("Failed", False), ("yes", True), ("no", False)])
def test_marks_that_are_written_as_words(tmp_path, value, expected):
    save(tmp_path / "eval-a" / "with_skill", marks(value))
    assert collect(tmp_path)[0].assertions == {"check 1": expected}


def test_no_mark_is_not_a_failed_one(tmp_path):
    save(tmp_path / "eval-a" / "with_skill" / "run-1", {"assertion_results": [
        {"text": "right total", "passed": True}, {"text": "names the source"}, {"text": "under 200 words", "passed": None}, {"text": "right total", "passed": False}]})
    save(tmp_path / "eval-a" / "with_skill" / "run-2", marks(None), {"total_tokens": 900})
    (tmp_path / "eval-a" / "with_skill" / "run-3" / "outputs").mkdir(parents=True)
    save(tmp_path / "eval-a" / "with_skill" / "run-4", timing={"total_tokens": 1100, "duration_ms": 2000})
    (tmp_path / "eval-a" / "with_skill" / "notes").mkdir()
    save(tmp_path / "eval-a" / "without_skill", marks(False))
    runs = collect(tmp_path)
    assert [(r.passed, r.total, r.pass_rate) for r in runs] == [(1, 2, 0.5), (0, 0, None), (0, 0, None), (0, 0, None), (0, 1, 0.0)]
    assert runs[0].ungraded == ["names the source", "under 200 words"] and runs[0].assertions == {"right total": True, "right total (2)": False}
    result = summarize(runs)
    with_skill = result["run_summary"]["with_skill"]
    assert (with_skill["runs"], with_skill["graded"], with_skill["pass_rate"]["mean"], with_skill["tokens"]["mean"]) == (4, 1, 0.5, 1000)
    assert result["not_graded"] == {
        "runs": ["eval-a/with_skill/run-2", "eval-a/with_skill/run-3", "eval-a/with_skill/run-4"],
        "assertions": ["eval-a/with_skill/run-1: names the source", "eval-a/with_skill/run-1: under 200 words"]}
    text = to_text(result)
    assert "pass rate 50%" in text and "not graded, so in no rate:\n  eval-a/with_skill/run-2\n" in text and "run-1: names the source" in text


def test_a_configuration_that_nobody_graded(tmp_path):
    save(tmp_path / "eval-a" / "with_skill", marks(True))
    save(tmp_path / "eval-a" / "without_skill", timing={"total_tokens": 5})
    result = summarize(collect(tmp_path))
    assert result["run_summary"]["without_skill"]["pass_rate"]["mean"] is None and result["evals"] == {"eval-a": {"with_skill": 1.0, "without_skill": None}}
    assert result["compared"]["evals"] == [] and result["compared"]["left_out"] == ["eval-a"]
    assert "without_skill    1 runs  pass rate not graded" in to_text(result) and "no task has graded runs of both" in to_text(result)
    (tmp_path / "eval-a" / "with_skill" / "grading.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match=r"no mark in any grading\.json"):
        collect(tmp_path)


@pytest.mark.parametrize("timing,said", [
    ({"duration_ms": -1}, "duration_ms: -1 is negative"), ({"duration_ms": 5, "total_duration_seconds": -0.5}, "total_duration_seconds: -0.5 is negative"),
    ({"total_tokens": -3}, "total_tokens: -3 is negative"), ({"total_tokens": 12.5}, "12.5 is not a whole number"), ({"total_tokens": "900"}, '"900" is not a number'),
    ({"total_tokens": True}, "true is not a number"), ('{"total_tokens": NaN}', "NaN is not a number"), ('{"duration_ms": 1e999}', "Infinity is not a number"),
    ('{"duration_ms": -Infinity}', "-Infinity is not a number"), ('{"total_tokens": 1, "total_tokens": 2}', "'total_tokens' stands twice"),
    ("[1]", "expected an object"), ({"duration_ms": [3]}, "[3] is not a number")])
def test_times_and_tokens_that_cannot_be(tmp_path, timing, said):
    folder = save(tmp_path / "eval-a" / "with_skill", marks(True), timing)
    with pytest.raises(ValueError) as error:
        collect(tmp_path)
    assert said in str(error.value) and str(folder / "timing.json") in str(error.value)


def test_everything_that_is_wrong_is_told_at_once(tmp_path, capsys):
    save(tmp_path / "eval-a" / "with_skill", marks("?", {"result": False}), {"total_tokens": -1})
    save(tmp_path / "eval-b" / "with_skill", "{", {"duration_ms": "x"})
    assert main(["benchmark", str(tmp_path)]) == 2
    said = capsys.readouterr().err
    assert "5 values cannot be results:" in said and len(said.strip().splitlines()) == 6 and not (tmp_path / "benchmark.json").exists()


def test_zero_and_whole_numbers_with_a_point_are_fine(tmp_path):
    save(tmp_path / "eval-a" / "with_skill", marks(True), {"total_tokens": 900.0, "duration_ms": 0})
    [run] = collect(tmp_path)
    assert run.seconds == 0 and run.tokens == 900 and isinstance(run.tokens, int)


def test_the_format_of_the_skill_creator(tmp_path):
    save(tmp_path / "eval-1" / "with_skill" / "run-1", marks(True, False, key="expectations", summary={"passed": 1, "failed": 1, "total": 2, "pass_rate": 0.5},
                                                             timing={"total_duration_seconds": 191.0}))
    [run] = collect(tmp_path)
    assert run.assertions == {"check 1": True, "check 2": False} and run.seconds == 191 and run.tokens is None and not run.notes


def test_a_summary_stands_in_for_marks_and_must_agree_with_them(tmp_path):
    save(tmp_path / "a" / "with_skill", {"summary": {"passed": 3, "total": 4}})
    save(tmp_path / "b" / "with_skill", marks(True, False, summary={"passed": 2, "total": 2}))
    save(tmp_path / "c" / "with_skill", marks(True, None, summary={"passed": 1, "total": 2}))
    save(tmp_path / "d" / "with_skill", marks(True, summary={"pass_rate": 1.0}))
    runs = collect(tmp_path)
    assert [(r.passed, r.total) for r in runs] == [(3, 4), (1, 2), (1, 1), (1, 1)]
    result = summarize(runs)
    assert result["notes"] == ["b/with_skill/grading.json: the summary says 2 of 2 passed, the marks say 1 of 2; the marks count"]
    assert "files that contradict themselves:\n  b/with_skill/grading.json: the summary says 2 of 2" in to_text(result)


@pytest.mark.parametrize("grading,said", [
    ({"summary": {"passed": 3, "total": 2}}, "summary: 3 passed of 2"), ({"summary": {"passed": -1, "total": 2}}, "-1 is negative"),
    ({"summary": {"passed": "1", "total": 2}}, '"1" is not a number'), ({"summary": [1]}, "summary must be an object"),
    ({"assertion_results": {"a": True}}, "must be a list of objects"), ({"expectations": [True]}, "expectations must be a list of objects"),
    (marks(True, timing=5), "timing must be an object"), (marks(True, timing={"total_tokens": -5}), "-5 is negative")])
def test_summaries_and_lists_of_the_wrong_kind(tmp_path, grading, said):
    save(tmp_path / "a" / "with_skill", grading)
    with pytest.raises(ValueError) as error:
        collect(tmp_path)
    assert said in str(error.value) and "grading.json" in str(error.value)


def tasks(folder: Path, differences: list[float], checks: int = 20) -> None:
    for number, difference in enumerate(differences):
        for config, share in (("with_skill", 0.25 + difference), ("without_skill", 0.25)):
            save(folder / f"eval-{number}" / config, marks(*(i < round(share * checks) for i in range(checks))), {"total_tokens": 1000 + 100 * number * (config == "with_skill")})


def test_the_interval_of_the_difference(tmp_path):
    tasks(tmp_path, [0.5, 0.25, 0.0, 0.75, 0.25])
    result = summarize(collect(tmp_path))
    assert result["run_summary"]["delta"]["pass_rate"] == 0.35
    low, high = result["compared"]["delta_ci95"]["pass_rate"]
    reach = 2.7764 * statistics.stdev([0.5, 0.25, 0.0, 0.75, 0.25]) / math.sqrt(5)  # 2.7764: Student's t with 4 degrees of freedom
    assert low == pytest.approx(0.35 - reach, abs=0.002) and high == pytest.approx(0.35 + reach, abs=0.002)
    assert result["compared"]["delta_ci95"]["time_seconds"] is None
    lines = to_text(result).splitlines()
    assert lines[2].split() == ["difference", "pass", "rate", "+35", "points", "tokens", "+200"]
    assert lines[3].startswith("95% interval") and "pass rate +0 to +70 points  tokens +4 to +396" in lines[3]


def test_the_interval_holds_the_truth_19_times_in_20():
    draw, held = random.Random(3), 0
    for _ in range(2000):
        found = [(draw.gauss(0.1, 0.2), 1) for _ in range(6)]
        low, high = __import__("brillq_playbook.benchmark", fromlist=["_interval"])._interval(found)
        held += low <= 0.1 <= high
    assert 0.93 <= held / 2000 <= 0.97


def test_few_or_equal_tasks_give_no_interval(tmp_path):
    tasks(tmp_path / "few", [0.5, 0.25, 0.0])
    tasks(tmp_path / "one", [0.5])
    tasks(tmp_path / "equal", [0.5] * 4)
    tasks(tmp_path / "luck", [0.5, -0.25, 0.25, -0.1])
    said = {name: to_text(summarize(collect(tmp_path / name))) for name in ("few", "one", "equal", "luck")}
    assert "3 tasks are too few" in said["few"] and "1 task is too few" in said["one"]
    assert "Every task shows the same difference" in said["equal"] and "pass rate +" not in said["equal"].split("95% interval")[-1].splitlines()[0]
    assert "can be luck" in said["luck"] and "can be luck" not in said["equal"]


def test_an_interval_stays_between_all_and_nothing(tmp_path):
    tasks(tmp_path, [0.75, -0.25, 0.75, 0.75])
    assert summarize(collect(tmp_path))["compared"]["delta_ci95"]["pass_rate"][1] == 1.0
