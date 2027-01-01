"""The experiment with agents (validation/agents.py): its tasks are complete, and it reads replies correctly.

That every solution passes the checks of its task is tested by the workflow "Validation".
"""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if not (ROOT / "validation" / "agents.py").is_file():
    pytest.skip("the experiment is not part of the source archive", allow_module_level=True)


def script(name):
    """A module of the folder validation/, which is not a package."""
    spec = importlib.util.spec_from_file_location(name, ROOT / "validation" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


agents, effect, open_models = script("agents"), script("effect"), script("open_models")
FINAL, TRIAL = agents.tasks(), agents.tasks(trial=True)
FENCE = "```"


def test_every_skill_has_three_tasks_and_one_for_trying_out():
    skills = sorted(path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md"))
    assert len(skills) == 10
    assert sorted(task.skill for task in FINAL) == sorted(skills * 3)
    assert sorted(task.skill for task in TRIAL) == skills


@pytest.mark.parametrize("task", FINAL + TRIAL, ids=lambda task: task.name)
def test_a_task_is_complete(task):
    assert task.brief and task.files and task.solution
    assert len(task.checks) >= 4 and all(task.checks.values()), "a check without the requirement that it checks"
    assert "brillq" not in (task.opening + "".join(task.checks.values())).lower(), "the task must not name what is to be tested"
    for name, text in task.solution.items():
        if name.endswith(".py"):
            modules = {alias.name for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Import) for alias in node.names}
            modules |= {node.module or "" for node in ast.walk(ast.parse(text)) if isinstance(node, ast.ImportFrom)}
            assert not any(module.startswith("brillq") for module in modules)


def test_the_two_agents_read_the_same_but_for_the_skill():
    with_skill = agents.SYSTEM + agents.LOADED.format(name=FINAL[0].skill, text=agents.skill_text(FINAL[0].skill))
    assert with_skill.startswith(agents.SYSTEM) and "brillq" not in agents.SYSTEM.lower()
    assert agents.skill_text(FINAL[0].skill).startswith("# ")
    assert list(agents.descriptions()) == sorted({task.skill for task in FINAL})


def parts(text, complete=True, alone=None):
    return agents.parts_of(text, complete, alone)


def test_files_and_commands_in_a_reply():
    reply = f"I write two files.\n\nFILE: a.py\n{FENCE}python\nprint(1)\n{FENCE}\n\n**FILE: `data/b.md`**\n````\n{FENCE}\nx\n{FENCE}\n````\nThen:\n{FENCE}bash\n$ python a.py\nls\n{FENCE}\n"
    files, commands, cut = parts(reply)
    assert files == {"a.py": "print(1)\n", "data/b.md": f"{FENCE}\nx\n{FENCE}\n"}
    assert commands == ["python a.py\nls"] and cut == []


def test_a_reply_that_was_cut_off():
    reply = f"FILE: a.py\n{FENCE}python\nprint(1)"
    assert parts(reply, complete=False) == ({}, [], ["a.py"])
    assert parts(reply, complete=True)[0] == {"a.py": "print(1)\n"}  # only the closing fence was forgotten


def test_code_without_a_name_is_the_only_file_to_be_written():
    reply = f"{FENCE}python\nx = 1\n{FENCE}\nand\n{FENCE}python\nx = 1\ny = 2\n{FENCE}"
    assert parts(reply)[0] == {}
    assert parts(reply, alone="a.py")[0] == {"a.py": "x = 1\ny = 2\n"}


def test_long_output_is_shortened_in_the_middle():
    text = agents.shortened("a" * 5000 + "end")
    assert len(text) < 2700 and text.endswith("end") and "2,403 characters left out" in text
    assert agents.shortened("short") == "short"


def test_which_files_count():
    task = next(task for task in FINAL if task.name == "tracing/across-processes")
    made = {"tracing.py": "1", "shop.py": "2", "helper.py": "3", "example.py": "4", "notes.md": "5"}
    assert task.handed_in(made) == {"tracing.py": "1", "shop.py": "2", "helper.py": "3"}
    made |= {"tracing.py": "from ids import new\nimport json\n", "ids.py": "import hexa.small\n", "hexa/small.py": "import tracing\n", "test_tracing.py": "import tracing\n"}
    assert set(task.delivered(task.handed_in(made))) == {"tracing.py", "shop.py", "ids.py", "hexa/small.py"}, "tests are not part of it"


@pytest.mark.skipif(sys.platform == "win32", reason="the experiment runs on Linux")
def test_checks_tell_right_from_wrong(tmp_path):
    task = next(task for task in TRIAL if task.name == "trial/tools")
    assert set(agents.grade(task, task.solution).values()) == {""}
    wrong = agents.grade(task, {"results.py": "def show(rows, most=1500):\n    return 'No rows.'\n"})
    assert wrong["check_no_rows"] == "" and all(text for name, text in wrong.items() if name != "check_no_rows")


class Scripted:
    """Stands in for a model and gives these replies, one after the other."""

    model = "scripted"

    def __init__(self, *replies, written=50):
        self.replies, self.asked, self.written = list(replies), [], written

    def ask(self, messages, limit, slot=-1, seed=0, temperature=0.0):
        self.asked.append(list(messages))
        read = 100 + self.written * (len(self.asked) - 1)
        return {"text": self.replies.pop(0), "complete": True, "read": read, "read_again": 0, "written": self.written, "seconds": 1.0}


@pytest.fixture
def no_jail(monkeypatch):
    if sys.platform == "win32":
        pytest.skip("the experiment runs on Linux")
    run = agents.run
    monkeypatch.setattr(agents, "run", lambda command, folder, seconds, guest: run(command, folder, seconds, False))


WRITTEN = f"FILE: results.py\n{FENCE}python\n%s{FENCE}\n"


def test_an_agent_sees_what_comes_out_and_corrects_it(no_jail):
    task = next(task for task in TRIAL if task.name == "trial/tools")
    model = Scripted("I begin.\n" + WRITTEN % "def show(rows, most=1500):\n    return 1 / 0\n" + "\nDONE", WRITTEN % task.solution["results.py"], "DONE")
    done = agents.work(task, True, 1, model, 0)
    assert (done["finished"], done["replies"], done["written"], done["failed"]) == (True, 3, 150, {})
    assert done["files"] == task.solution
    assert "ZeroDivisionError" in model.asked[1][-1]["content"] and "5 replies are left" in model.asked[1][-1]["content"]
    assert "The example works." in model.asked[2][-1]["content"]
    assert task.skill in model.asked[0][0]["content"]
    assert done["messages"][-1] == {"role": "assistant", "content": "DONE"}


def test_the_example_of_the_task_stays_as_it_is(no_jail):
    task = next(task for task in TRIAL if task.name == "trial/tools")
    own = (WRITTEN % "print('All is well.')\n").replace("results.py", "example.py")
    model = Scripted(own + WRITTEN % "def show(rows, most=1500):\n    return 1 / 0\n" + "\nDONE", *["DONE"] * 5)
    done = agents.work(task, True, 1, model, 0)
    assert "example.py belongs to the task and stays as it is" in model.asked[1][-1]["content"]
    assert "ZeroDivisionError" in model.asked[1][-1]["content"] and "All is well." not in model.asked[1][-1]["content"]
    assert set(done["files"]) == {"results.py"} and len(done["failed"]) == 5


def test_an_agent_without_the_skill_that_never_finishes(no_jail):
    task = next(task for task in TRIAL if task.name == "trial/tools")
    model = Scripted(*["Let me think."] * 6)
    done = agents.work(task, False, 1, model, 0)
    assert (done["finished"], done["replies"], len(done["failed"])) == (False, 6, 5)
    assert "skill" not in model.asked[0][0]["content"]
    assert "There is no file and no command in your reply" in model.asked[1][-1]["content"]
    assert agents.work(task, False, 1, Scripted(*["Let me think."] * 6, written=6000), 0)["replies"] == 2  # its memory is full


def test_questions_wait_until_the_memory_has_room_for_them():
    server = open_models.Server("gemma-4-e4b", 1, 4, 1000)
    held, seen = threading.Event(), []

    def ask(tokens):
        with server._room(tokens):
            seen.append(tokens)
            held.wait(5)

    first = [threading.Thread(target=ask, args=(tokens,)) for tokens in (500, 400)]
    for thread in first:
        thread.start()
    while len(seen) < 2:
        time.sleep(0.001)
    waiting = threading.Thread(target=ask, args=(5000,))  # more than there is: it waits until nobody else asks
    waiting.start()
    waiting.join(0.05)
    assert sorted(seen) == [400, 500]
    held.set()
    for thread in (*first, waiting):
        thread.join(5)
    assert seen[-1] == 5000


CALL = "<|channel|>analysis<|message|>Look first.<|end|><|start|>assistant<|channel|>{}<|message|>{}<|call|>"


@pytest.mark.parametrize(("raw", "commands"), [
    (CALL.format("commentary to=container.exec code", json.dumps({"cmd": ["bash", "-lc", "ls -la\npython example.py"]})), ["ls -la\npython example.py"]),
    (CALL.format("commentary to=container.exec json", json.dumps({"cmd": ["python", "-c", "print('a b')"]})), ["python -c 'print('\"'\"'a b'\"'\"')'"]),
    ("<|channel|>analysis to=python code<|message|>print(1)", ["python - <<'END_OF_PROGRAM'\nprint(1)\nEND_OF_PROGRAM"]),
    ("<|start|>assistant to=functions.shell<|channel|>commentary json<|message|>{\"command\": \"echo '```'\"}<|call|>", ["echo '```'"]),
])
def test_a_call_of_the_shell_that_gpt_oss_knows_counts_as_a_command(raw, commands):
    assert agents.parts_of(open_models.said(raw), True, None) == ({}, commands, [])


def test_what_gpt_oss_says_is_told_apart_from_what_it_thinks():
    final = "FILE: a.py\n```python\nx = 1\n```\n\nDONE"
    assert open_models.said(f"<|channel|>analysis<|message|>Easy.<|end|><|start|>assistant<|channel|>final<|message|>{final}<|return|>") == final
    assert open_models.said(f"<|channel|>final<|message|>{final}") == final
    assert open_models.said("<|channel|>analysis<|message|>Cut off while thin") == ""
    other = open_models.said(CALL.format("commentary to=repo_browser.open_file json", '{"path": "a.py"}'))
    assert other == '(a call of the tool repo_browser.open_file: {"path": "a.py"})' and agents.parts_of(other, True, None) == ({}, [], [])


def test_a_model_at_an_address_can_do_the_tasks_too(monkeypatch):
    asked = []

    class Provider(BaseHTTPRequestHandler):
        def do_POST(self):
            asked.append((self.path, self.headers["Authorization"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            answer = json.dumps({"choices": [{"message": {"content": None}, "finish_reason": "length"}],
                                 "usage": {"prompt_tokens": 120, "completion_tokens": 30, "prompt_tokens_details": {"cached_tokens": 100}}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, *args):
            pass

    monkeypatch.setenv("API_KEY", "secret")
    with HTTPServer(("127.0.0.1", 0), Provider) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with agents.answering("model-x", Path(), f"http://127.0.0.1:{server.server_port}/v1/") as model:
                reply = model.ask([{"role": "user", "content": "Hello"}], 50)
        finally:
            server.shutdown()
    assert asked == [("/v1/chat/completions", "Bearer secret", {"model": "model-x", "messages": [{"role": "user", "content": "Hello"}], "max_completion_tokens": 50})]
    assert {key: reply[key] for key in reply if key != "seconds"} == {"text": "", "complete": False, "read": 120, "read_again": 100, "written": 30}


def run_of(model, task, number, skill, failed, **values):
    return {"model": model, "task": task, "run": number, "skill": skill, "failed": failed, "checks": 10, "finished": True, "replies": 2, "read": 3000.0,
            "read_again": 1000.0, "written": 1000.0, "seconds": 100.0, "waited": 1.0, "lines": 50, "findings": 2, "complexity": 3.0, "broken": 0, **values}


def test_what_the_skills_change():
    found = [run_of(model, f"{skill}/{i}", number, with_skill, failed=(1 if with_skill else 3) if i else 0, written=2000.0 if with_skill else 1000.0)
             for model in ("a", "b") for skill in ("x", "y") for i in range(3) for number in (1, 2, 3) for with_skill in (True, False)]
    met = effect.compare(found, "requirements met")
    assert [met[key]["value"] for key in ("with", "without", "difference")] == [0.9333, 0.8, 0.1333]
    low, high = met["difference"]["interval"]
    assert 0 < low < 0.1333 < high <= 0.2
    assert met["with"]["interval"][0] < 0.9333 < met["with"]["interval"][1] and met["without"]["interval"][1] > 0.8
    assert effect.compare(found, "errors in a task")["difference"]["value"] == -1.3333
    assert effect.compare(found, "tasks solved in all three runs")["with"]["value"] == 0.3333
    assert effect.cost(found[1]) == 2000 + 100 + 5000
    assert effect.compare(found, "cost of a task")["difference"]["value"] == round(12100 / 7100 - 1, 4)
    assert effect.compare(found, "cost of a solved task")["with"]["value"] == 3 * 12100
    assert effect.better_and_worse(found) == {"better": 8, "worse": 0, "the same": 4}
    assert effect.compare(found, "requirements met") == met, "the same draws every time"
    unsolved = [{**run, "failed": 1} for run in found]
    assert effect.compare(unsolved, "cost of a solved task")["difference"] is None
    assert effect.text("requirements met", met)[:3] == ["93.3%", "80.0%", "+13.3"]
    assert effect.text("cost of a task", effect.compare(found, "cost of a task"))[:3] == ["12,100", "7,100", "+70.4%"]
    assert effect.text("errors in a task", effect.compare(found, "errors in a task"))[:3] == ["0.67", "2.00", "-1.33"]
