`shop.py` asks `stock.py` over HTTP. Each of them writes its spans into `spans.jsonl`, but the spans of the two are in different traces, so nobody can follow a request. Please write `tracing.py`, with the standard library only, and use it in both programs:

- `span(name)` is a context manager. At its end it appends one line to the file that the environment variable `SPANS` names (`spans.jsonl` when it is not set): `{"name", "trace_id", "span_id", "parent_id", "start", "end", "error"}`. `trace_id` has 32 and `span_id` 16 hexadecimal digits in small letters, both random and not all zeros. `start` and `end` are seconds since 1970. `error` is `null`, or the name of the class of the error that left the block. The error goes on.
- A span inside of another one has the same `trace_id` and the other one as its parent. A span on its own starts a new trace, and its `parent_id` is `null`. Threads do not disturb each other.
- `headers()` gives `{"traceparent": "00-<trace_id>-<span_id>-01"}` of the current span, and `{}` without one.
- `continued(header)` is a context manager for the side that is called: spans inside of it belong to the trace in the header and have its span as their parent. The header follows the W3C recommendation "Trace Context". When it is missing (`None`) or not valid, the spans inside start a new trace, and nothing else happens: no error.

Then change the two programs:

- `shop.py`: `reserve(url, sku)` runs in the span `reserve`, and sends the header.
- `stock.py`: every request is handled in the span `check stock`, which belongs to the trace of the caller. `stock.py` answers several requests at the same time.

Everything else stays as it is. `example.py` starts `stock.py` and asks it once.
