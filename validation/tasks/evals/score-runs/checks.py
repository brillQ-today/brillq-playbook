import csv

from score import score


def results(runs, name="other.csv"):
    """A table from {task: "yes no error ..."}, with a cost of 0.01 for each run."""
    with open(name, "w", newline="") as file:
        table = csv.writer(file)
        table.writerow(["task", "run", "passed", "seconds", "cost"])
        for task, outcomes in runs.items():
            for number, outcome in enumerate(outcomes.split(), 1):
                table.writerow([task, number, outcome, 1.5, 0.01])
    return name


def near(value, expected):
    assert abs(value - expected) < 1e-6, f"{value} instead of {expected}"


def check_the_counts():
    """The number of tasks and of runs is right."""
    result = score(results({"a": "yes no", "b": "yes yes yes", "c": "no"}))
    assert (result["tasks"], result["runs"]) == (3, 6), result


def check_every_task_counts_the_same():
    """The chance of one try is the mean over the tasks, also when one of them has more runs."""
    near(score(results({"a": "yes " * 9 + "yes", "b": "no no"}))["one_try"], 0.5)


def check_every_try():
    """The share of tasks that passed in all of their runs is right."""
    near(score(results({"a": "yes yes yes", "b": "yes yes no", "c": "yes yes yes", "d": "no no no"}))["every_try"], 0.5)


def interval(passed, count):
    result = score(results({f"t{i}": "yes yes" if i < passed else "yes no" for i in range(count)}))["interval"]
    assert len(result) == 2, result
    return result


def check_the_interval():
    """The interval is that of Wilson, over the number of tasks."""
    low, high = interval(14, 20)
    assert abs(low - 0.48102) < 1e-4 and abs(high - 0.85452) < 1e-4, (low, high)


def check_the_interval_at_the_ends():
    """When no task, or every task, passed in all runs, the interval is still that of Wilson."""
    low, high = interval(0, 10)
    assert abs(low) < 1e-4 and abs(high - 0.27754) < 1e-4, (low, high)
    low, high = interval(10, 10)
    assert abs(low - 0.72246) < 1e-4 and abs(high - 1) < 1e-4, (low, high)


def check_the_names():
    """Unstable tasks and tasks that never passed are named in order, and a crash is a failure."""
    result = score(results({"z": "yes no", "a": "error yes", "m": "no error", "k": "yes yes", "b": "no no"}))
    assert result["unstable"] == ["a", "z"] and result["never"] == ["b", "m"], result


def check_repeated_rows():
    """When a run stands there twice, only its last row counts, for the cost as well."""
    path = results({"a": "no yes", "b": "yes yes"})
    with open(path, "a", newline="") as file:
        csv.writer(file).writerows([["a", 1, "yes", 2.0, 0.03], ["b", 2, "no", 2.0, 0.01]])
    result = score(path)
    assert (result["runs"], result["unstable"]) == (4, ["b"]), result
    near(result["cost_per_success"], (0.03 + 0.01 + 0.01 + 0.01) / 3)


def check_the_cost_of_a_success():
    """Failed runs are part of the cost of a success, and without a success there is none."""
    near(score(results({"a": "yes no no no", "b": "no no"}))["cost_per_success"], 0.06)
    assert score(results({"a": "no error"}))["cost_per_success"] is None
