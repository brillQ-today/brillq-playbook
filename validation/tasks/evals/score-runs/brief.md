We let our agent do a set of tasks, each of them several times, because it does not always come to the same end. `results.csv` has one row for every run. Please write `score.py`, which says how good and how reliable the agent is:

`score(path: str) -> dict`

The columns are `task`, `run`, `passed`, `seconds` and `cost`. `passed` is `yes`, `no`, or `error` when the run has crashed. A crash is a run that has not passed. When a run was repeated by hand, the same task and run stand there twice: then only the last of these rows counts.

The result has these keys. Shares are numbers between 0 and 1, and nothing is rounded.

- `tasks` and `runs`: how many there are.
- `one_try`: how likely a task is done in one try. This is the share of passed runs of each task, and the mean of these shares over all tasks. Every task counts the same, also when it has more runs than others.
- `every_try`: the share of tasks that passed in all of their runs.
- `interval`: the 95 % interval of `every_try` after Wilson (the Wilson score interval, with z = 1.96), as a list of two numbers.
- `unstable`: the names of the tasks that passed in some runs but not in all, sorted.
- `never`: the names of the tasks that never passed, sorted.
- `cost_per_success`: the cost of all runs divided by the number of runs that passed, or `None` when no run passed.

`example.py` scores a small table.
