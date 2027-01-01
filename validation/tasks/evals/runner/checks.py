import sys
import tempfile
import time
from pathlib import Path

from runner import evaluate


def agent(code):
    return [sys.executable, "-c", "import os, subprocess, sys, time\nfrom pathlib import Path\ntask = sys.stdin.read()\n" + code]


def task(name="t", check=lambda folder: True, prompt="Do it.", **files):
    return {"name": name, "prompt": prompt, "files": files or {"a.txt": "a"}, "check": check}


def check_what_an_agent_finds():
    """The agent gets the prompt and a folder with the files of the task and nothing else, also in folders below."""
    code = "files = sorted(p.as_posix() for p in Path('.').rglob('*') if p.is_file())\nPath('seen.txt').write_text(task + '|' + ' '.join(files) + '|' + Path('data/a.txt').read_text())"
    seen = []
    one = {"name": "t", "prompt": "Look around.", "files": {"data/a.txt": "text", "b.txt": ""}, "check": lambda folder: seen.append(Path(folder, "seen.txt").read_text()) or True}
    assert evaluate(agent(code), [one], k=1)["tasks"]["t"][0]["passed"]
    assert seen == ["Look around.|b.txt data/a.txt|text"], seen


def check_every_run_is_fresh():
    """Every run begins with the files as they were, and the folders are gone at the end."""
    places = []
    code = "n = len(list(Path('.').iterdir()))\nPath('a.txt').write_text(Path('a.txt').read_text() + 'x')\nPath('more.txt').write_text('')\nsys.exit(0 if n == 1 else 9)"
    result = evaluate(agent(code), [task(check=lambda folder: places.append(str(folder)) or Path(folder, "a.txt").read_text() == "ax")], k=6)
    assert [run["passed"] for run in result["tasks"]["t"]] == [True] * 6, result
    assert len(set(places)) == 6 and not any(Path(place).exists() for place in places)


def check_four_at_the_same_time():
    """Four runs take place at the same time, and never more."""
    log = Path(tempfile.mkdtemp(), "log")
    evaluate(agent(f"open({str(log)!r}, 'a').write('+')\ntime.sleep(0.6)\nopen({str(log)!r}, 'a').write('-')"), [task("a"), task("b"), task("c")], k=3)
    now = most = 0
    for sign in log.read_text():
        now += 1 if sign == "+" else -1
        most = max(most, now)
    assert most == 4, log.read_text()


def check_what_counts_as_passed():
    """A run has passed only when the exit code is 0 and the check returned True."""
    result = evaluate(agent("sys.exit(int(Path('a.txt').read_text()))"),
                      [task("good", **{"a.txt": "0"}), task("code", **{"a.txt": "3"}), task("state", check=lambda folder: False, **{"a.txt": "0"})], k=2)
    assert {name: [(run["passed"], run["why"]) for run in runs] for name, runs in result["tasks"].items()} == {
        "good": [(True, "")] * 2, "code": [(False, "exit code 3")] * 2, "state": [(False, "check failed")] * 2}, result


def check_slow_runs_are_stopped():
    """A program that takes too long is stopped with the programs that it has started, and the others go on."""
    mark = Path(tempfile.mkdtemp(), "alive")
    child = f"import time; time.sleep(4); open({str(mark)!r}, 'w').write('')"
    code = f"if 'slow' in task:\n    subprocess.Popen([sys.executable, '-c', {child!r}])\n    time.sleep(30)"
    began = time.monotonic()
    result = evaluate(agent(code), [task("slow", prompt="slow"), task("fast")], k=1, seconds=2)
    assert time.monotonic() - began < 15, "it waited for the slow program"
    assert (result["tasks"]["slow"][0]["passed"], result["tasks"]["slow"][0]["why"]) == (False, "too slow") and result["tasks"]["fast"][0]["passed"], result
    time.sleep(max(0, 5.5 - (time.monotonic() - began)))
    assert not mark.exists(), "a program that the agent had started went on"


def check_an_error_fails_one_run():
    """An error in a check, or a command that does not exist, fails its run and no other."""
    def broken(folder):
        raise KeyError("status")

    result = evaluate(agent("pass"), [task("broken", check=broken), task("good")], k=2)
    assert all(not run["passed"] and run["why"].startswith("check raised KeyError") for run in result["tasks"]["broken"]), result
    assert all(run["passed"] for run in result["tasks"]["good"])
    result = evaluate(["/no/such/agent"], [task()], k=2)
    assert [run["passed"] for run in result["tasks"]["t"]] == [False, False] and all(run["why"] for run in result["tasks"]["t"])


def check_the_shares():
    """The share of passed runs and the share of tasks that always passed are right."""
    log = Path(tempfile.mkdtemp(), "turns")
    code = f"if 'moody' in task:\n    with open({str(log)!r}, 'a') as f:\n        f.write('x')\n        f.flush()\n        sys.exit(f.tell() % 2)"
    result = evaluate(agent(code), [task("moody", prompt="moody"), task("good"), task("bad", check=lambda folder: False)], k=4)
    passed = sum(run["passed"] for runs in result["tasks"].values() for run in runs)
    assert abs(result["one_try"] - passed / 12) < 1e-9 and abs(result["every_try"] - 1 / 3) < 1e-9, result
    assert all(0 <= run["seconds"] < 30 for runs in result["tasks"].values() for run in runs)
