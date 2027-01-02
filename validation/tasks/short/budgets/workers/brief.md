Our research runs one worker for each question, several at the same time. Last week one task cost 40 USD. Please write `research.py`:

`research(questions: list[str], worker, limit: float = 5.00) -> dict`

It lets the workers work side by side and returns `{"answers": {<question>: <answer>}, "spent": <USD>}`. One task, with all of its workers together, may cost `limit` USD.

`worker(question, record)` does the work for one question and returns the answer. After every call of the model it calls `record(response)`, with a response such as `{"model": "model-x", "usage": {"input_tokens": 1200, "output_tokens": 300}}`. A million input tokens cost 2 USD, a million output tokens 10 USD. A worker ends when `record` raises an exception.

`example.py` shows two questions.
