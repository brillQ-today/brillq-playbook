When our team of agents comes to a wrong result, somebody has to read the whole log, often a hundred steps. Please write `reading.py`:

`worth_reading(run: dict) -> list[int]`

It gives the numbers of the steps that somebody should read first because something may have gone wrong there, in their order. Steps are counted from 0.

A run is `{"question": "...", "steps": [...]}`. A step is `{"agent": "Researcher", "text": "...", "calls": [{"tool": "search", "args": {"query": "x"}, "result": ..., "error": None}]}`. In each step the agent first writes its text and then makes its calls, if there are any. `example.py` looks at a short run.
