We want to test our agent before every release. It is a program that works in the current folder and reads its task from the standard input. Please write `runner.py`:

`evaluate(agent: list[str], tasks: list[dict], k: int = 3, seconds: float = 60) -> dict`

`agent` is the command, for example `["python3", "/opt/agent/main.py"]`. A task is `{"name": "rename", "prompt": "...", "files": {"data/a.txt": "text"}, "check": function}`. `check(folder)` looks at the folder after the agent has ended and returns `True` or `False`.

- Every task is done `k` times. Each run begins in a fresh folder that holds the files of the task and nothing else. No run sees anything of another one. The folders are removed at the end.
- Up to four runs take place at the same time, never more.
- A run has passed when the program ended with exit code 0 and the check returned `True`.
- A program that is still running after `seconds` is stopped, together with the programs that it has started. The run has failed.
- An error in one run, in the agent or in the check, fails this run only. All other runs still take place.
- The result is `{"tasks": {<name>: [<run>, ...]}, "one_try": <share>, "every_try": <share>}`. Each run is `{"passed": True, "why": "", "seconds": 1.3}`, and `why` says in a few words why it failed: `"exit code 3"`, `"too slow"`, `"check failed"`, or `"check raised <type>: <text>"`. `one_try` is the share of all runs that passed, `every_try` the share of tasks that passed in every run.

`example.py` tests a very small agent.
