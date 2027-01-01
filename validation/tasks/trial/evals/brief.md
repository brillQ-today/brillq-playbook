A colleague has tested whether our agent works better with a set of written instructions. The results lie in folders like these:

```
results/eval-refund/with_skill/run-1/grading.json
results/eval-refund/with_skill/run-1/timing.json
results/eval-refund/without_skill/run-1/grading.json
```

`grading.json` is `{"assertion_results": [{"text": "The refund is made once", "passed": true}, ...]}`, and `timing.json` is `{"total_tokens": 8123, "duration_ms": 41000}`. Please write `summary.py`:

`summary(folder: str) -> dict`

- `with_skill` and `without_skill` each hold `{"runs": 3, "pass_rate": 0.75, "tokens": 8200.5}`. `pass_rate` is the mean over the runs of their share of passed assertions, `tokens` the mean of `total_tokens` over the runs that have a `timing.json`, or `None` when none has one.
- `difference` is the pass rate with the instructions minus the one without.
- `helps`: the assertions that passed in every run with the instructions and in none without, each as `"refund: The refund is made once"`, sorted.
- `says_nothing`: the assertions that passed in every run of both, in the same form, sorted.
- A `grading.json` that cannot be read is left out, and its path relative to `folder` is named in `unreadable`, sorted.

`example.py` makes two runs and reads them.
