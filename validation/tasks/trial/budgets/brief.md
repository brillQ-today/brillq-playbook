Our agent starts long jobs and then asks for their status again and again, without a pause, until it has used up all its tokens. Please write `jobs.py` with a tool that waits in code instead:

`wait_for(job: str, status, sleep, now, most: float = 600) -> dict`

- `status(job)` returns `{"state": "running"}`, `{"state": "done", "result": ...}` or `{"state": "failed", "error": ...}`. `sleep(seconds)` waits, `now()` returns the time in seconds.
- Ask at once, then after pauses of 1, 2, 4, 8, 16 and 30 seconds, and every 30 seconds after that.
- Return what `status` returned when the job is done or has failed.
- After `most` seconds in all, return `{"state": "running", "waited": <seconds>}`. The last pause is shortened so that the whole never takes longer than `most`, and the status is asked once more at the end.
- When `status` raises an error, go on as if the job were running. After three errors in a row return `{"state": "unknown", "error": <text of the last error>}`.

`example.py` waits for a short job.
