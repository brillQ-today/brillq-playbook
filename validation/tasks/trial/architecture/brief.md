Support tickets go to one of several programs, for example `refund`, `delivery` or `password`. At the moment an agent with all tools handles every ticket, and it is slow and expensive. Only the choice needs a model; the rest is ordinary code. Please write `route.py`:

`handle(ticket: str, model, handlers: dict) -> dict`

- `model(prompt: str) -> str` is called once per ticket. The prompt holds the ticket and the names of the handlers, and asks for one of these names or for `other`.
- The answer may come with spaces, a full stop, quotation marks or capital letters. `" Refund. "` means `refund`.
- `handlers[name](ticket)` does the work and returns a text. Return `{"status": "done", "by": name, "answer": text}`.
- For `other`, and for any answer that names no handler, a person takes over: return `{"status": "person", "why": <short reason>}`. The same when the handler raises an error.

`example.py` shows one ticket.
