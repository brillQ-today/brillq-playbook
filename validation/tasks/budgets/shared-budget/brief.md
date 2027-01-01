Our research runs one worker for each question, several at the same time. Last week one task cost 40 USD, because every worker had a limit of its own and nobody added them up. Please write `research.py`:

`research(questions: list[str], worker, total: float = 5.00, each: float = 2.00) -> dict`

`worker(question, record)` does the work for one question and returns its answer. After every call of the model it calls `record(response)`, where the response looks like `{"model": "model-x", "usage": {"input_tokens": 1200, "output_tokens": 300}}`. A million input tokens cost 2 USD, a million output tokens 10 USD.

- Up to four workers run at the same time.
- When a worker has spent more than `each`, its next `record` raises an exception that ends this worker, and the others go on. The call of `record` that takes it over the limit raises already.
- When all workers together have spent more than `total`, `record` raises in every worker that is still running, and workers that have not begun do not begin.
- A worker that fails with an error of its own does not disturb the others. What it has spent counts.
- Return `{"answers": {<question>: <answer>}, "stopped": {<question>: <why>}, "spent": <USD in total>}`. Every question is in one of the two. Why is `"own budget"`, `"total budget"` or `"error: <text of the error>"`.

`example.py` shows two questions that stay within the budget.
