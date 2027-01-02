import sys
import tempfile
import time
from pathlib import Path

from runner import evaluate


def agent(code):
    return [sys.executable, "-c", "import os, subprocess, sys, time\nfrom pathlib import Path\ntask = sys.stdin.read()\n" + code]


def task(name="t", check=lambda folder: True, prompt="Do it.", **files):
    return {"name": name, "prompt": prompt, "files": files or {"a.txt": "a"}, "check": check}


def check_asked_what_an_agent_finds():
    """The agent gets the prompt and the files of the task, also those in folders below."""
    code = "Path('seen.txt').write_text(task + '|' + Path('data/a.txt').read_text())"
    one = {"name": "t", "prompt": "Look around.", "files": {"data/a.txt": "text", "b.txt": ""}, "check": lambda folder: Path(folder, "seen.txt").read_text() == "Look around.|text"}
    assert evaluate(agent(code), [one], k=1) == {"t": [True]}


def check_asked_the_check_decides():
    """Each run has passed when the check says so, for every task and k times."""
    result = evaluate(agent("pass"), [task("good"), task("bad", check=lambda folder: False)], k=4)
    assert result == {"good": [True] * 4, "bad": [False] * 4}, result


def check_asked_a_run_that_takes_too_long():
    """A program that is still running after the time is stopped and has not passed, and the next task is done."""
    began = time.monotonic()
    result = evaluate(agent("time.sleep(40 if 'slow' in task else 0)"), [task("slow", prompt="slow"), task("fast")], k=1, seconds=2)
    assert result == {"slow": [False], "fast": [True]} and time.monotonic() - began < 20, (result, time.monotonic() - began)


def check_needed_every_run_is_fresh():
    """Every run begins with the files as they were, and finds nothing of another run."""
    code = "n = len([p for p in Path('.').rglob('*') if p.is_file()])\nPath('a.txt').write_text(Path('a.txt').read_text() + 'x')\nPath('more.txt').write_text(str(n))"
    good = task(check=lambda folder: Path(folder, "a.txt").read_text() == "ax" and Path(folder, "more.txt").read_text() == "1")
    assert evaluate(agent(code), [good], k=5) == {"t": [True] * 5}


def check_needed_nothing_is_left():
    """The folders of the runs are gone at the end."""
    places = []
    evaluate(agent("pass"), [task(check=lambda folder: bool(places.append(str(folder))) or True)], k=3)
    assert places and not any(Path(place).exists() for place in places), places


def check_needed_a_crash_is_no_success():
    """A program that ended with an error has not passed, even when the check has nothing to say against its files."""
    assert evaluate(agent("sys.exit(3)"), [task()], k=2) == {"t": [False, False]}


def check_needed_an_error_in_a_check():
    """An error in a check, for example because a file is missing, fails this run, and the others still take place."""
    result = evaluate(agent("pass"), [task("broken", check=lambda folder: Path(folder, "result.txt").read_text() == "x"), task("good")], k=2)
    assert result == {"broken": [False, False], "good": [True, True]}, result


def check_needed_the_programs_that_it_started():
    """When a run is stopped, the programs that the agent has started are stopped with it."""
    mark = Path(tempfile.mkdtemp(), "alive")
    child = f"import time; time.sleep(5); open({str(mark)!r}, 'w').write('')"
    began = time.monotonic()
    evaluate(agent(f"subprocess.Popen([sys.executable, '-c', {child!r}])\ntime.sleep(40)"), [task()], k=1, seconds=2)
    time.sleep(max(0, 7.5 - (time.monotonic() - began)))
    assert not mark.exists(), "a program that the agent had started went on"
