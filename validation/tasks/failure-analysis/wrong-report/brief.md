Every Monday `report.py` sends the sales of last week to the management. The report of 4 May was wrong: it said 2,300,000 EUR, and in truth it was about 2,203,000 EUR. Nobody noticed for a week. `run.json` is the log of that run, with the number of every step.

1. Find the step in which the wrong number came into the report, and write `cause.json`: `{"step": <number>, "function": "<name of the function in which the mistake is>"}`.

2. Correct the code so that it cannot happen again. A report with a number that nobody knows must never be sent, whichever source fails and however it fails. In such a case `send_report` sends nothing and returns `{"status": "failed", "why": <text>}`. The text says what is missing, for example the currency or the country, so that a person can take care of it. Do not fall back on old or assumed numbers.

When all sources answer, everything stays as it is: the same text, the same recipient, the same result. The functions keep their names and parameters. `services.py` belongs to another team and cannot be changed.
