We pay three providers for the calls of our agents, and the sums that we work out ourselves never agree with their bills. Please write `bill.py`:

`cost(response: dict, prices: dict) -> float` returns what one call cost in USD. `response` is the JSON that the provider sent.

`bill(responses: list[dict], prices: dict) -> dict` returns `{"total": <USD>, "models": {<name>: <USD>}}` for many calls, with the names as they stand in `prices`.

- The providers count their tokens in different ways. `usage.md` says how. Every token is paid once, at the price of its kind.
- `prices` holds USD per million tokens, for example `{"model-a": {"input": 2.0, "cached": 0.2, "written": 2.5, "output": 10.0}}`. `cached` is the price of input that was read from the cache, `written` that of input that was written to it. When one of these two is missing, the price of `input` applies.
- A response names the exact version of the model, such as `model-a-mini-2026-08-07`. Its price is that of the longest name in `prices` with which the version begins.
- A call must never be counted as free by mistake: a model without a price raises `LookupError`, and a response without any usage raises `ValueError`.
- Single parts of the usage may be missing or `null`. They count as zero.

`example.py` works out one call.
