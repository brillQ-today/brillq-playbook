When a team of agents comes to a wrong result, somebody has to read its whole log. Please write `evidence.py`, which lists the places that are worth reading first:

`evidence(run: dict, silent: tuple[str, ...] = ()) -> list[dict]`

A run is `{"question": "...", "steps": [...]}`. A step is `{"agent": "Researcher", "text": "...", "calls": [{"tool": "search", "args": {"query": "x"}, "result": ..., "error": None}]}`. In each step the agent first writes its text and then makes its calls, if any. Steps are counted from 0.

Every finding is `{"step": 3, "agent": "Researcher", "kind": "...", "detail": "..."}`. There are four kinds:

- `"failed call"`: a call whose `error` is not `None`. The detail is the name of the tool, a colon, a space, and the error.
- `"empty result"`: a call without an error whose result is `None`, `""`, `[]` or `{}`. The detail is the name of the tool. Tools named in `silent` return nothing when all is well, so they are left out.
- `"repeated call"`: a call of the same tool with the same arguments for the third time in the run, and every further one. The order of the arguments makes no difference. The detail is the name of the tool.
- `"number from nowhere"`: a number in the text of a step that stands neither in the question nor in any text, result or error of an earlier step. The detail is the number as it stands in the text. Numbers are compared by their value: `1,240`, `1240` and `1240.0` are the same. Whole numbers from 0 to 10 are left out. A number that stands in a text several times is listed once.

The findings are sorted by step, and within a step in the order of the four kinds above. `example.py` looks at a short run.
