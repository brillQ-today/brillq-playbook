We want to test our agent before every release. It is a program that works in the current folder and reads its task from the standard input. Please write `runner.py`:

`evaluate(agent: list[str], tasks: list[dict], k: int = 3, seconds: float = 60) -> dict`

`agent` is the command, for example `["python3", "/opt/agent/main.py"]`. A task is `{"name": "rename", "prompt": "...", "files": {"data/a.txt": "text"}, "check": function}`. `check(folder)` looks at the folder after the agent has ended and returns `True` or `False`. Every task is done `k` times, and a run may take `seconds`.

The result says for each task which of its runs have passed: `{"rename": [True, False, True]}`. `example.py` tests a very small agent.
