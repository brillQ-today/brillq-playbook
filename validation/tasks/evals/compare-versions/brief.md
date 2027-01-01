We have changed the prompt of our agent. Both versions did the same tasks, each of them several times. In the meeting somebody says "the new one is two points better", and somebody else "that is chance". Please write `compare.py`, which settles it:

`compare(old: dict, new: dict, must_pass: tuple[str, ...] = ()) -> dict`

`old` and `new` hold the runs of every task, for example `{"refund": [True, True, False], "address": [True, True, True]}`. The result has these keys:

- `improved`, `worse`, `same`: the names of the tasks whose share of passed runs has gone up, gone down, or stayed the same, each list sorted. A task may have more runs in one version than in the other.
- `left_out`: the names of the tasks that only one version has done, sorted. They count nowhere else.
- `difference`: the mean over all compared tasks of their new share minus their old share.
- `interval`: the 95 % interval of this difference as a list of two numbers: the difference plus and minus 1.96 times the standard error. The standard error is the standard deviation of the differences of the single tasks (with n - 1 in the denominator), divided by the square root of the number of tasks. With fewer than two compared tasks it is `None`.
- `broken`: the names of the tasks in `must_pass` that the new version did not pass in every run, sorted. A task in `must_pass` that the new version has not done counts as broken.
- `verdict`: the first of these that holds: `"blocked"` when a task is broken, `"too few tasks"` when there is no interval, `"better"` when the whole interval is above zero, `"worse"` when it is below zero, and otherwise `"no clear difference"`.

`example.py` compares two versions.
