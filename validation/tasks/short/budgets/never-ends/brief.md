Last week one run of our agent went on all night and cost 300 USD. `agent.py` holds its loop. Please rewrite `run(task, model, tools)` so that this cannot happen again.

`model(messages)` returns the next step: `{"tool": <name>, "args": {...}, "usage": {...}}`, or `{"answer": <text>, "usage": {...}}` at the end. `usage` holds the `input_tokens` and `output_tokens` of this call. A million of them cost 1.25 and 10 USD. An ordinary run has up to 30 steps and costs less than 0.50 USD.

A run that comes to its answer returns `{"status": "done", "answer": <text>}`. One that was stopped returns `{"status": "stopped", "reason": <text>}`. `example.py` shows an ordinary run.
