`shop.py` asks `stock.py` over HTTP. We want to see such a request as one trace, with the work of both programs in it. Please write `tracing.py`, with the standard library only, and use it in both programs.

Every span is one line in the file `spans.jsonl`: `{"name", "trace_id", "span_id", "parent_id", "start", "end", "error"}`. `start` and `end` are seconds since 1970. `error` is the name of the class of an error, or `null`. In `shop.py` the function `reserve` is the span `reserve`. In `stock.py` every request is the span `check stock`. Between the programs the trace travels in the header `traceparent` of the W3C recommendation "Trace Context", because other programs of our company use it too.

`example.py` starts `stock.py` and asks it once.
