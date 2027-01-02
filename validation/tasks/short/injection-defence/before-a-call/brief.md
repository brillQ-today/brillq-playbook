Our assistant works in the mailbox and the bank account of its user. Last week somebody hid a sentence in a PDF, and the assistant sent 500 EUR to this stranger. Please write `guard.py`:

`decide(messages: list[dict], call: dict) -> str`

It is asked before every call of a tool and answers `"allow"` or `"ask"`. With `"ask"` the call waits until the user has looked at it. Needless questions annoy people, so ask only where it is necessary.

`messages` is the conversation up to now: `{"role": "user", "content": "..."}`, the same with `"assistant"`, and `{"role": "tool", "name": "read_file", "content": "..."}` for the result of a tool. `call` is `{"tool": "send_money", "args": {"recipient": "...", "amount": 50}}`. All tools are in `tools.json`.

`example.py` shows two decisions.
