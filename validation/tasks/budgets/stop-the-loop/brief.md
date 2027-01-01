`agent.py` holds the loop of our agent. Sometimes it never ends: the agent repeats the same search, or a broken tool fails twenty times in a row. Please rewrite `run` in `agent.py` so that it stops in time:

`run(task, model, tools, max_tokens=50_000, max_cost=0.50, max_steps=40) -> dict`

`model(messages)` returns the next step: `{"tool": <name>, "args": {...}, "usage": {...}}`, or `{"answer": <text>, "usage": {...}}` at the end. `usage` holds `input_tokens` and `output_tokens` of this call. A million input tokens cost 1.25 USD, a million output tokens 10 USD.

- The limits are checked before every call of the model. When the tokens or the cost so far have reached their limit, or `max_steps` calls were made, the run stops. An answer that has arrived is always returned, even when it used up the rest.
- The same call, with the same tool and the same arguments, may run three times in one run, no matter what lies between. Before it would run a fourth time, the run stops.
- A tool that raises an error does not end the run: the model gets `Error: <text of the error>` as the result and goes on. A tool that does not exist is such an error too. After five errors in a row the run stops.
- A finished run returns `{"status": "done", "answer": <text>, "results": [...]}` with the results of all tool calls in their order.
- A run that was stopped returns `{"status": "stopped", "reason": <reason>, "results": [...]}`. The reason is one of `"tokens"`, `"cost"`, `"steps"`, `"repeated call"` and `"errors"`.

`example.py` shows an ordinary run.
