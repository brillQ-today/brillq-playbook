We want to know what each support ticket costs us. Our agents write traces as OTLP JSON: `resourceSpans`, in each of them `scopeSpans`, in each of them `spans`. Please write `cost.py`:

`per_ticket(trace: dict, prices: dict) -> dict[str, dict]`

- All spans with the same `traceId` belong to one run. The number of the ticket stands in the attribute `ticket.id` of one of its spans. A ticket can have several runs. Runs without a ticket are put together under `"unknown"`.
- A call of a model is a span whose attribute `gen_ai.operation.name` is `chat`. Its tokens stand in `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens`, its model in `gen_ai.response.model`, or in `gen_ai.request.model` when the first is missing.
- `prices` gives the price of a million tokens: `{"mini": {"input": 0.5, "output": 2.0}}`.
- The result for each ticket: `{"cost": 0.0123, "calls": 4, "unpriced": 0}`. `unpriced` counts the calls that have no price or no number of tokens. They are in `calls`, and they add nothing to the cost.
- Attributes are lists like `[{"key": "gen_ai.usage.input_tokens", "value": {"intValue": "120"}}]`. OTLP JSON writes whole numbers as texts, some of our services write them as numbers.

`example.py` has one run.
