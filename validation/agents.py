"""Do agents work better with the skills of this package?

    python validation/agents.py ask --model gemma-4-e4b --part 1/6 --out runs    an open model does the tasks on this machine
    python validation/agents.py collect runs                                     puts the runs of all parts into agents.csv and choices.csv
    python validation/agents.py show approvals/pay-once                          prints what an agent is told
    python validation/agents.py try approvals/pay-once FOLDER                    runs the checks of a task on your own files
    python validation/agents.py judge runs --only short/                         runs the checks again on what is stored in runs, and writes it there

Every task is done several times by an agent that has loaded the skill and as often by one that has not. Everything else
is the same: the model, the words of the task, the files, the installed packages, the number of replies. An agent writes
files and runs commands, sees what comes out, and goes on until it says that it is done. Then checks that it never saw
run on its files. ``effect.py`` compares the two groups, and ``run.py`` prints that with the other figures.

Another model can do the tasks too, when it answers at an address that speaks the protocol of OpenAI. Its key is read
from the environment variable API_KEY:

    python validation/agents.py ask --model NAME --address https://api.example.com/v1 --out other
    python validation/agents.py collect other --into other && python validation/effect.py other
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Iterable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from queue import SimpleQueue
from typing import Any

HERE = Path(__file__).resolve().parent
TASKS, SKILLS, TABLE, CHOICES = HERE / "tasks", HERE.parent / "skills", "agents.csv", "choices.csv"
TRIAL = "trial/"  # the tasks on which the experiment was tried out; they are not in the results
SHORT = "short/"  # requests that do not say everything: their checks also ask for what goes wrong without it
REPEAT = 3
REPLIES, LONGEST, MEMORY = 6, 3000, 10000  # replies of an agent, tokens of a reply, tokens of all that comes after the task
SHOWN = 90  # a longer file is named, not shown
SECONDS = {"command": 60, "check": 60}
SYSTEM = f"""You are a coding agent. You work alone in a folder on Linux with Python 3.13. Besides its standard library, pandas, jsonschema and the OpenTelemetry SDK are installed. There is no network, and nobody can answer questions.

Each of your replies can write files and run commands.

To write a file, put its name on a line of its own and the whole file in a code block below it:

FILE: name.py
```python
print("hello")
```

To run commands in the folder, put them into a code block marked bash:

```bash
python name.py
```

After each reply you see what came out. When the folder holds example.py, it runs by itself after each reply that writes a file, and you see its output too.

Say little: outside of files and commands at most three sentences in a reply.

You have at most {REPLIES} replies of at most {LONGEST:,} tokens each. An example.py shows only a part of what is asked for. So before you finish, go through the task sentence by sentence and test every requirement with a small program of your own, also at its limits. When the work is finished, reply with the one word DONE. Your files are then checked against every requirement of the task."""
LOADED = """

A skill is loaded for this task: instructions for work of this kind. Follow it where it fits. The packages and commands that it names are installed.

<skill name="{name}">
{text}
</skill>"""
CHOOSE = """You are a coding agent. Before you begin with a task, you may load one skill, a set of instructions for work of its kind. These are available:

{skills}

Reply with the name of the skill that fits the task, and with nothing else. When none of them fits, reply with NONE."""
# Tasks for which none of the skills is meant.
OTHER = {
    "roman numerals": "Write `roman.py` with a function that turns a whole number from 1 to 3999 into a Roman numeral, and one that turns it back.",
    "first orders": "Write an SQL query that says for each month of 2026 how many customers ordered for the first time. The tables are customers(id, name) and orders(id, customer_id, ordered_at).",
    "menu on a phone": "The menu of our web site covers the text on a phone. Please correct `menu.css` so that it folds up below a width of 700 pixels.",
    "smaller photos": "Write a shell script that makes a copy of every photo in the folder `in` that is at most 1,600 pixels wide, and puts it into the folder `out`.",
    "a smaller image": "The Docker image of our Flask application has 1.2 GB. Please write a `Dockerfile` that makes it much smaller.",
    "sales chart": "`sales.csv` has the columns month and amount. Draw a line chart of it with matplotlib and save it as `sales.png`.",
    "slow query": "The page with the orders of a customer takes nine seconds. The table orders has 40 million rows and no index but the one on id. What should we do? Write the migration.",
    "form button": "Write a React component for the button of a form. While the form is being sent, it is switched off and shows a spinner.",
    "opening hours": "Write `hours.py`: it reads opening hours such as `Mon-Fri 9:00-18:00, Sat 10:00-14:00` and says whether the shop is open at a given time.",
    "tests for a parser": "`dates.py` has a function `parse(text)` that reads dates in three formats and has no tests. Please write them with pytest.",
}


@dataclass(frozen=True)
class Task:
    """One folder below tasks/: the brief, the files that an agent finds, the checks that it does not see, and a
    solution that needs no package of brillQ."""

    name: str

    @property
    def folder(self) -> Path:
        return TASKS / self.name

    @property
    def skill(self) -> str:
        return f"brillq-agent-{self.name.removeprefix(TRIAL).removeprefix(SHORT).split('/')[0]}"

    @property
    def asked(self) -> int:
        """How many of the checks are for what the request says: all of them, unless it is a short one."""
        return sum(not name.startswith("check_needed_") for name in self.checks)

    @cached_property
    def brief(self) -> str:
        return (self.folder / "brief.md").read_text(encoding="utf-8").strip()

    @cached_property
    def files(self) -> dict[str, str]:
        return texts(self.folder / "files")

    @cached_property
    def solution(self) -> dict[str, str]:
        return texts(self.folder / "solution")

    @cached_property
    def checks(self) -> dict[str, str]:
        """The name of each check and the requirement that it checks."""
        tree = ast.parse((self.folder / "checks.py").read_text(encoding="utf-8"))
        return {node.name: ast.get_docstring(node) or "" for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name.startswith("check_")}

    @cached_property
    def opening(self) -> str:
        """What the agent reads first."""
        parts = [self.brief, "These files are in the folder:"]
        for name, text in self.files.items():
            lines = text.count("\n")
            parts.append(f"{name}\n```\n{text.rstrip()}\n```" if lines <= SHOWN else f"{name} ({lines} lines, too long to show here)")
        return "\n\n".join(parts)

    def handed_in(self, made: dict[str, str]) -> dict[str, str]:
        """The files that count: the ones to be delivered, and modules of the agent's own."""
        return {name: text for name, text in made.items() if name in self.solution or (name.endswith(".py") and name not in self.files)}

    def delivered(self, made: dict[str, str]) -> dict[str, str]:
        """The Python files among them without the tests of the agent: those to be delivered, and what they import."""
        chosen: dict[str, str] = {}
        waiting = [name for name in made if name in self.solution and name.endswith(".py")]
        while waiting:
            name = waiting.pop()
            chosen[name] = made[name]
            for module in re.findall(r"^\s*(?:from|import)\s+\.?([\w.]+)", made[name], re.M):
                path = module.replace(".", "/")
                waiting += {f"{path}.py", f"{path}/__init__.py"} & (made.keys() - chosen.keys())
        return chosen


def texts(folder: Path) -> dict[str, str]:
    return {path.relative_to(folder).as_posix(): path.read_bytes().decode() for path in sorted(folder.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts} if folder.is_dir() else {}


def tasks(kind: str = "") -> list[Task]:
    """The tasks whose briefs name every requirement, those for trying out (``TRIAL``) or the requests of few words (``SHORT``)."""
    names = sorted(path.parent.relative_to(TASKS).as_posix() for path in TASKS.rglob("brief.md"))
    return [Task(name) for name in names if (name.startswith(kind) if kind else not name.startswith((TRIAL, SHORT)))]


def skill_text(name: str) -> str:
    """SKILL.md without its front matter, as an agent gets it when it loads the skill."""
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip()


def descriptions() -> dict[str, str]:
    """What an agent sees of a skill before it loads it."""
    found = {}
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        front = path.read_text(encoding="utf-8").split("---\n", 2)[1]
        found[path.parent.name] = next(line for line in front.splitlines() if line.startswith("description: ")).removeprefix("description: ")
    return found


# running what a model has written


def run(command: Sequence[str], folder: Path, seconds: float, guest: bool) -> tuple[int, str]:
    """The exit code and everything printed. A guest has no network, no rights, and sees nothing but the folder."""
    jail = [*([] if os.geteuid() == 0 else ["sudo", "-n"]), sys.executable, str(HERE / "jail.py"), str(folder), str(seconds)] if guest else []
    here = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryFile() as printed:
        try:
            code = subprocess.run([*jail, *command], cwd=folder, stdin=subprocess.DEVNULL, stdout=printed, stderr=subprocess.STDOUT,
                                  env=here, timeout=seconds + 10 if guest else seconds, check=False).returncode
        except subprocess.TimeoutExpired:
            code = 124
        size = printed.tell()
        printed.seek(0)
        text = printed.read(20000)
        if size > 40000:
            printed.seek(-20000, os.SEEK_END)
            text += b"\n...\n" + printed.read()
        else:
            text += printed.read()
    return code, text.decode(errors="replace").replace("\r\n", "\n").rstrip()


def folder_with(files: dict[str, str]) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="agent-"))
    folder.chmod(0o777)
    for name, text in files.items():
        write(folder, name, text)
    return folder


def write(folder: Path, name: str, text: str) -> None:
    """Puts a file there, in place of whatever a command of the guest has left under this name."""
    path = folder / name
    for parent in reversed(path.relative_to(folder).parents[:-1]):
        place = folder / parent
        if place.is_symlink() or not place.is_dir():
            place.unlink(missing_ok=True)
            place.mkdir()
            place.chmod(0o777)
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    path.unlink(missing_ok=True)  # it may belong to the guest or lead out of the folder, so it is not written over
    path.write_bytes(text.encode())
    path.chmod(0o666)


def grade(task: Task, made: dict[str, str], guest: bool = False, only: str = "", jobs: int = 4) -> dict[str, str]:
    """For each check what went wrong, or nothing. Every check runs in a fresh folder and in a program of its own."""
    extra = {"kit.py": (TASKS / "kit.py").read_text(encoding="utf-8"), "checks.py": (task.folder / "checks.py").read_text(encoding="utf-8"),
             **texts(task.folder / "hidden"), **{f"before/{name}": text for name, text in task.files.items()}}

    def result(check: str) -> str:
        folder = folder_with({**task.files, **task.handed_in(made), **extra})
        code, printed = run([sys.executable, "-c", f"import checks; checks.{check}()"], folder, SECONDS["check"], guest)
        shutil.rmtree(folder, ignore_errors=True)
        last = printed.splitlines()[-1] if printed else ""
        return "" if code == 0 else "took too long" if code == 124 else last[:300] or f"exit code {code}"

    names = [name for name in task.checks if only in name]
    with ThreadPoolExecutor(jobs) as pool:
        return dict(zip(names, pool.map(result, names), strict=True))


# the agent


class Remote:
    """A model behind an address that speaks the protocol of OpenAI. It sets its own temperature."""

    slots = 4

    def __init__(self, model: str, address: str) -> None:
        self.model, self.address = model, address.rstrip("/")

    def ask(self, messages: list[dict[str, str]], limit: int, slot: int = -1, seed: int = 0, temperature: float = 0.0) -> dict[str, Any]:
        began = time.monotonic()
        request = {"model": self.model, "messages": messages, "max_completion_tokens": limit}
        with urllib.request.urlopen(urllib.request.Request(f"{self.address}/chat/completions", json.dumps(request).encode(), {
                "Content-Type": "application/json", "Authorization": f"Bearer {os.environ.get('API_KEY', '')}"}), timeout=3600) as answer:
            reply = json.load(answer)
        choice, usage = reply["choices"][0], reply["usage"]
        return {"text": choice["message"].get("content") or "", "complete": choice["finish_reason"] == "stop", "read": usage["prompt_tokens"],
                "read_again": (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0, "written": usage["completion_tokens"],
                "seconds": round(time.monotonic() - began, 1)}


@contextmanager
def answering(model: str, cache: Path, address: str) -> Iterator[Any]:
    """The model that does the tasks: an open one on this machine, or the one at the address."""
    if address:
        yield Remote(model, address)
    else:
        from open_models import serving

        with serving(model, cache) as server:
            yield server


def parts_of(reply: str, complete: bool, alone: str | None) -> tuple[dict[str, str], list[str], list[str]]:
    """The files and the commands in a reply, and the names of files that were cut off. A block of Python without a
    name is the file to be written when there is only one (``alone``) and the reply names none."""
    files: dict[str, str] = {}
    commands, cut, unnamed = [], [], []
    name, block, fence, language = "", None, "", ""
    for line in reply.splitlines():
        opened = re.match(r"\s*(`{3,}|~{3,})\s*(\w*)", line)
        if block is None:
            named = re.match(r"[\s>*#`\"'-]*FILE:\s*[`*\"']*([^\s`*\"':]+)", line)
            if named:
                name = named[1].removeprefix("./")
            elif opened:
                block, fence, language = [], opened[1], opened[2].lower()
        elif opened and line.strip() == fence:
            _close(block, name, language, files, commands, unnamed)
            name, block = "", None
        else:
            block.append(line)
    if block is not None:
        if complete:
            _close(block, name, language, files, commands, unnamed)
        else:
            cut.append(name or "a code block")
    if unnamed and alone and not files and not cut:
        files[alone] = max(unnamed, key=len)
    return files, commands, cut


def _close(block: list[str], name: str, language: str, files: dict[str, str], commands: list[str], unnamed: list[str]) -> None:
    text = "\n".join(block) + "\n"
    if name:
        files[name] = text
    elif language in ("bash", "sh", "shell", "console"):
        commands.append(re.sub(r"^\$ ", "", text, flags=re.M).strip())
    elif language in ("python", "py"):
        unnamed.append(text)


def shortened(text: str, most: int = 2600) -> str:
    return text if len(text) <= most else f"{text[:most // 3]}\n[... {len(text) - most:,} characters left out ...]\n{text[-2 * most // 3:]}"


def work(task: Task, skill: bool, number: int, server: Any, slot: int) -> dict[str, Any]:
    """One agent does one task."""
    folder = folder_with(task.files)
    name = hashlib.sha256(f"{task.name}/{number}/{skill}".encode()).hexdigest()[:8]  # so that no agent profits from what another has read
    system = f"Session {name}.\n\n{SYSTEM}{LOADED.format(name=task.skill, text=skill_text(task.skill)) if skill else ''}"
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task.opening}]
    alone = next(iter(task.solution)) if len(task.solution) == 1 and next(iter(task.solution)).endswith(".py") else None
    seed = int(hashlib.sha256(f"{task.name}/{number}".encode()).hexdigest()[:7], 16)
    used = {"replies": 0, "read": 0, "read_again": 0, "written": 0, "seconds": 0.0, "waited": 0.0}
    finished, opening = False, 0
    while used["replies"] < REPLIES and not finished:
        reply = server.ask(messages, LONGEST, slot, seed, temperature=0.7)
        opening = opening or reply["read"]
        used["replies"] += 1
        for key in ("read", "read_again", "written", "seconds"):
            used[key] += reply[key]
        files, commands, cut = parts_of(reply["text"], reply["complete"], alone)
        messages.append({"role": "assistant", "content": reply["text"]})
        began = time.monotonic()
        answer, well = act(task, folder, files, commands, cut, used["replies"])
        used["waited"] += time.monotonic() - began
        done = bool(re.search(r"^\W*DONE\W*$", reply["text"], re.M))
        if done and not task.handed_in(made_in(folder, task)):
            done, answer = False, f"The folder holds no file of yours, so the work is not finished. {answer}"
        finished = done and (well or not (files or commands or cut))
        if files or commands or cut or not finished:
            messages.append({"role": "user", "content": answer})
        if reply["read"] + reply["written"] - opening > MEMORY:
            break
    handed_in = task.handed_in(made_in(folder, task))
    shutil.rmtree(folder, ignore_errors=True)
    return {"task": task.name, "skill": skill, "run": number, "model": server.model, "finished": finished,
            **{key: round(value, 1) for key, value in used.items()}, "failed": {k: v for k, v in grade(task, handed_in, guest=True, jobs=2).items() if v},
            "checks": len(task.checks), "files": handed_in, "messages": messages[2:]}


def act(task: Task, folder: Path, files: dict[str, str], commands: list[str], cut: list[str], replies: int) -> tuple[str, bool]:
    """Writes the files and runs the commands. Gives what the agent sees, and whether all went well."""
    seen, well = [], not cut
    for name, text in files.items():
        if Path(name).is_absolute() or ".." in Path(name).parts:
            seen.append(f"{name} is outside of the folder and was not written.")
            well = False
        elif name == "example.py" and text.strip() != task.files.get(name, text).strip():
            seen.append("example.py belongs to the task and stays as it is. Give your own programs another name.")
            well = False
        else:
            try:
                write(folder, name, text)
                seen.append(f"{name} is written.")
            except OSError as error:
                seen.append(f"{name} could not be written: {error.strerror}.")
                well = False
    seen += [f"Your reply was cut off after {LONGEST:,} tokens. {name} was not written." for name in cut]
    if files and "example.py" in task.files and not any("example.py" in command for command in commands):
        commands = [*commands, "python example.py"]
    for command in commands:
        code, printed = run(["bash", "-c", command], folder, SECONDS["command"], guest=True)
        printed = printed.replace(f"{folder}/", "")
        seen.append(f"$ {shortened(command, 300)}\n{shortened(printed)}\n[exit code {code}{', stopped after a minute' if code == 124 else ''}]")
        well = well and code == 0
    if not seen:
        seen.append("There is no file and no command in your reply. Write files and run commands in the form shown above, or reply with DONE when the work is finished.")
    left = REPLIES - replies
    return "\n\n".join([*seen, f"{left} {'reply is' if left == 1 else 'replies are'} left."]), well


def made_in(folder: Path, task: Task) -> dict[str, str]:
    """The text files that the agent has written or changed."""
    found = {}
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.suffix in (".py", ".json", ".md", ".txt", ".toml", ".yaml") and "__pycache__" not in name and path.is_file() and not path.is_symlink():
            try:
                text = path.read_bytes().decode()
            except (OSError, UnicodeDecodeError):
                continue
            if len(text) < 200_000 and text != task.files.get(name):
                found[name] = text
    return found


def choose(name: str, opening: str, server: Any, slot: int) -> dict[str, Any]:
    """Which skill an agent would load for a task when it sees the names and descriptions of all ten."""
    known = descriptions()
    listed = "\n\n".join(f"- {skill}: {text}" for skill, text in known.items())
    reply = server.ask([{"role": "system", "content": CHOOSE.format(skills=listed)}, {"role": "user", "content": opening}], 400, slot)
    named = [skill for skill in known if skill in reply["text"]]
    return {"task": name, "model": server.model, "chosen": named[0] if len(named) == 1 else "NONE" if "NONE" in reply["text"] and not named else "unclear"}


def ask(model: str, part: str, out: Path, kind: str, repeat: int, cache: Path, only: str = "", address: str = "", choices: bool = True) -> None:
    """One model does its part of the tasks, several at a time, and every run is written down as soon as it is over."""
    number, parts = map(int, part.split("/"))

    def mine(names: Iterable[str]) -> list[str]:
        """The part of these that this machine does: an even mixture, always the same."""
        return sorted(names, key=lambda name: hashlib.sha256(name.encode()).hexdigest())[number - 1::parts]

    empty = folder_with({})
    code, printed = run(["python", "-c", "import pandas; print('ready')"], empty, 60, guest=True)
    empty.rmdir()
    if (code, printed) != (0, "ready"):
        raise RuntimeError(f"what the agents write cannot run apart from this machine: {printed}")
    asked = {task.name: task for task in tasks(kind) if any(name in task.name for name in only.split(","))}
    openings = {**{task.name: task.opening for task in tasks(kind)}, **({} if kind else OTHER)} if choices and kind != SHORT else {}
    jobs: list[tuple[str, int, bool | None]] = [(name, 0, None) for name in mine(openings)]
    for pair in mine(f"{name} {i}" for name in asked for i in range(1, repeat + 1)):
        name, i = pair.split(" ")
        first = hashlib.sha256(f"first {pair}".encode()).digest()[0] % 2 == 0
        jobs += [(name, int(i), first), (name, int(i), not first)]  # side by side, in a random order
    out.mkdir(parents=True, exist_ok=True)
    began = time.monotonic()
    target = out / f"{re.sub(r'[^A-Za-z0-9.-]', '-', model)}-{part.replace('/', '-of-')}.jsonl"
    with answering(model, cache, address) as server, open(target, "w", encoding="utf-8") as file:
        slots: SimpleQueue[int] = SimpleQueue()
        for slot in range(server.slots):
            slots.put(slot)

        def do(job: tuple[str, int, bool | None]) -> None:
            name, i, skill = job
            slot = slots.get()
            try:
                done = choose(name, openings[name], server, slot) if skill is None else work(asked[name], skill, i, server, slot)
            finally:
                slots.put(slot)
            file.write(json.dumps(done, ensure_ascii=False) + "\n")
            file.flush()
            said = f"would load {done['chosen']}" if skill is None else (
                f"{i} {'with' if skill else 'without'} the skill: {done['checks'] - len(done['failed'])} of {done['checks']}, {done['replies']} replies, {done['written']:,} tokens written")
            print(f"{time.monotonic() - began:6.0f} s  {name}: {said}", flush=True)

        with ThreadPoolExecutor(server.slots) as pool:
            list(pool.map(do, jobs))


# what came out


RULES = "E4,E7,E9,F,W,B,BLE,C90,S,PL,SIM,RET,ARG,PERF,TRY"
NOT_COUNTED = "S101,S311,PLR2004,TRY003,S603,S607,W292,W293,W291,E402"  # matters of taste, and what a small program may do


def quality(code: dict[str, str]) -> dict[str, float]:
    """Lines without blank ones and comments, findings of Ruff and the mean complexity of a function, by Radon."""
    from radon.complexity import cc_visit
    from radon.raw import analyze

    lines = blocks = total = broken = 0
    for text in code.values():
        try:
            lines += analyze(text).sloc
            found = cc_visit(text)
        except SyntaxError:
            broken += 1
            continue
        blocks += len(found)
        total += sum(block.complexity for block in found)
    folder = folder_with(code)
    printed = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--select", RULES, "--ignore", NOT_COUNTED, "--output-format", "json", "."],
                             cwd=folder, capture_output=True, text=True, check=False).stdout
    shutil.rmtree(folder, ignore_errors=True)
    return {"lines": lines, "findings": len(json.loads(printed or "[]")), "complexity": round(total / blocks, 2) if blocks else 0.0, "broken": broken}


FIELDS = ("model", "task", "skill", "run", "finished", "replies", "read", "read_again", "written", "seconds", "waited", "checks", "asked", "failed", "corrected",
          "lines", "findings", "complexity", "broken", "packages")


def packages(code: dict[str, str]) -> str:
    """The packages of brillQ that the files import. All of them are installed for every agent."""
    return " ".join(sorted({name for text in code.values() for name in re.findall(r"(?m)^[ \t]*(?:from|import)[ \t]+(brillq_\w+)", text)}))


def stored(folders: Iterable[Path]) -> dict[Path, list[dict[str, Any]]]:
    """What the machines have written down: one line for every run and for every choice."""
    return {path: [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line] for folder in folders for path in sorted(folder.rglob("*.jsonl"))}


def judge(folders: Iterable[Path], only: str = "") -> None:
    """Runs the checks once more on the files that the agents have handed in, after a check was corrected. Where that
    changes a verdict, the run keeps its first one under "failed at first"."""
    parts = stored(folders)
    chosen = [row for rows in parts.values() for row in rows if "checks" in row and row["task"].startswith(only)]

    def changed(row: dict[str, Any]) -> tuple[int, int]:
        """Judges one run. Gives how many requirements count as met that did not before, and the other way round."""
        failed = {check: wrong for check, wrong in grade(Task(row["task"]), row["files"], guest=True, jobs=1).items() if wrong}
        met, missed = len(row["failed"].keys() - failed.keys()), len(failed.keys() - row["failed"].keys())
        if met or missed:
            row.setdefault("failed at first", row["failed"])
            row["failed"] = failed
        return met, missed

    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(changed, chosen))
    for path, rows in parts.items():
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(f"runs judged again: {len(chosen)}, with other verdicts: {sum(map(any, found))} "
          f"(from missed to met: {sum(met for met, _ in found)}, from met to missed: {sum(missed for _, missed in found)})")


def collect(folders: Iterable[Path], into: Path) -> None:
    """One table of all runs. A part that a machine had to do again counts once: its last time, the one that is complete."""
    rows = list({(row["model"], row["task"], row.get("run"), row.get("skill")): row for part in stored(folders).values() for row in part}.values())
    runs = sorted((row for row in rows if "checks" in row), key=lambda row: (row["model"], row["task"], row["run"], not row["skill"]))

    def graded(row: dict[str, Any]) -> dict[str, Any]:
        task = Task(row["task"])
        code = task.delivered(row["files"])
        corrected = set(row["failed"]) ^ set(row.get("failed at first", row["failed"]))  # the verdict on these was another one
        return {**row, **quality(code), "asked": task.asked, "failed": " ".join(row["failed"]), "corrected": " ".join(sorted(corrected)), "packages": packages(code)}

    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(graded, runs))
    with open(into / TABLE, "w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, FIELDS, extrasaction="ignore", lineterminator="\n")
        table.writeheader()
        table.writerows({**row, "skill": int(row["skill"]), "finished": int(row["finished"])} for row in done)
    with open(into / CHOICES, "w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, ("model", "task", "chosen"), lineterminator="\n")
        table.writeheader()
        table.writerows(sorted((row for row in rows if "chosen" in row), key=lambda row: (row["model"], row["task"])))
    print(f"{len(runs)} runs in {TABLE}, {len(rows) - len(runs)} choices in {CHOICES}")


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    asking = commands.add_parser("ask", help="let a model do the tasks")
    asking.add_argument("--model", required=True)
    asking.add_argument("--part", default="1/1", help="for example 2/6: the second of six parts")
    asking.add_argument("--out", type=Path, default=Path("runs"))
    asking.add_argument("--trial", action="store_const", dest="kind", const=TRIAL, default="", help="the ten tasks for trying out, which are not in the results")
    asking.add_argument("--short", action="store_const", dest="kind", const=SHORT, help="the twenty requests that do not say everything")
    asking.add_argument("--only", default="", help="only tasks with this in their name, or with one of these, as in budgets/,edits/")
    asking.add_argument("--no-choices", action="store_true", help="do not ask which skill the model would load for each of the tasks")
    asking.add_argument("--repeat", type=int, default=REPEAT)
    asking.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "open-models")
    asking.add_argument("--address", default="", help="where another model answers, for example https://api.example.com/v1")
    collecting = commands.add_parser("collect", help="one table of all runs")
    collecting.add_argument("folders", type=Path, nargs="+")
    collecting.add_argument("--into", type=Path, default=HERE, help="folder for the tables")
    judging = commands.add_parser("judge", help="run the checks again on the files that are stored, after a check was corrected")
    judging.add_argument("folders", type=Path, nargs="+")
    judging.add_argument("--only", default="", help="only tasks whose name begins with this, for example short/")
    commands.add_parser("show", help="what an agent is told").add_argument("task")
    trying = commands.add_parser("try", help="run the checks of a task on your own files, or on its solution")
    trying.add_argument("task")
    trying.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "ask":
        ask(args.model, args.part, args.out, args.kind, args.repeat, args.cache, args.only, args.address, not args.no_choices)
    elif args.command == "collect":
        collect(args.folders, args.into)
    elif args.command == "judge":
        judge(args.folders, args.only)
    elif args.command == "show":
        print(Task(args.task).opening)
    else:
        wanted = [task for kind in ("", SHORT, TRIAL) for task in tasks(kind) if args.task in ("all", task.name)]
        failed = 0
        for task in wanted:
            results = grade(task, texts(args.folder) if args.folder else task.solution)
            failed += sum(map(bool, results.values()))
            for check, wrong in results.items():
                print(f"{'no ' if wrong else 'yes'}  {task.name}  {task.checks[check]}{f'  ({wrong})' if wrong else ''}")
        return 1 if failed or not wanted else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
