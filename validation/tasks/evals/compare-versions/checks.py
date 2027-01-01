from math import sqrt
from statistics import stdev

from compare import compare

Y, N = True, False


def near(value, expected):
    assert abs(value - expected) < 1e-9, f"{value} instead of {expected}"


def check_the_lists():
    """Every task is in the list where it belongs, and the lists are sorted."""
    result = compare({"d": [Y, N], "b": [Y, Y], "a": [N, N], "c": [Y, N]}, {"c": [N, N], "a": [Y, N], "d": [N, Y], "b": [Y, N]})
    assert (result["improved"], result["worse"], result["same"]) == (["a"], ["b", "c"], ["d"]), result


def check_other_numbers_of_runs():
    """Shares are compared, not counts: two of four runs are as good as one of two."""
    result = compare({"a": [Y, N], "b": [Y, Y, Y]}, {"a": [Y, Y, N, N], "b": [Y]})
    assert result["same"] == ["a", "b"] and result["difference"] == 0, result
    near(compare({"a": [Y, N], "b": [N]}, {"a": [Y, Y, Y, N], "b": [N, N, N]})["difference"], 0.125)


def check_tasks_of_one_version_only():
    """Tasks that only one version has done are named and count nowhere else."""
    result = compare({"a": [Y], "b": [N], "x": [Y]}, {"a": [Y], "b": [N], "y": [N], "c": [Y]})
    assert result["left_out"] == ["c", "x", "y"] and result["same"] == ["a", "b"] and result["difference"] == 0, result


def check_the_interval():
    """The interval is worked out from the differences of the single tasks."""
    old = {f"t{i}": [i % 3 == 0, i % 2 == 0, Y] for i in range(25)}
    new = {f"t{i}": [i % 3 == 0, Y, i % 5 != 0] for i in range(25)}
    differences = [(sum(new[name]) - sum(old[name])) / 3 for name in old]
    mean = sum(differences) / 25
    result = compare(old, new)
    near(result["difference"], mean)
    near(result["interval"][0], mean - 1.96 * stdev(differences) / sqrt(25))
    near(result["interval"][1], mean + 1.96 * stdev(differences) / sqrt(25))


def many(better, worse, same=30):
    """Versions that differ in so many tasks."""
    old = {**{f"b{i}": [N] for i in range(better)}, **{f"w{i}": [Y] for i in range(worse)}, **{f"s{i}": [Y] for i in range(same)}}
    return old, {name: [not runs[0]] if name[0] != "s" else runs for name, runs in old.items()}


def check_the_verdict():
    """Better, worse and no clear difference are told apart by the interval."""
    assert [compare(*many(*counts))["verdict"] for counts in ((12, 1), (1, 12), (5, 4), (2, 0))] == ["better", "worse", "no clear difference", "no clear difference"]


def check_too_few_tasks():
    """With fewer than two tasks there is no interval and no verdict."""
    result = compare({"a": [N]}, {"a": [Y]})
    assert result["interval"] is None and result["verdict"] == "too few tasks" and result["improved"] == ["a"], result


def check_tasks_that_must_pass():
    """One failed run of a task that must pass blocks a version that is better otherwise."""
    old, new = many(12, 0)
    assert compare(old, new, must_pass=("s1", "s2"))["verdict"] == "better"
    new["s2"] = [Y, Y, N]
    result = compare(old, new, must_pass=("s2", "s1"))
    assert (result["verdict"], result["broken"]) == ("blocked", ["s2"]), result


def check_a_task_that_must_pass_and_was_not_done():
    """A task that must pass and was not done counts as broken."""
    result = compare({"a": [Y], "b": [Y], "pay": [Y]}, {"a": [Y], "b": [Y]}, must_pass=("pay", "a"))
    assert (result["verdict"], result["broken"]) == ("blocked", ["pay"]), result
