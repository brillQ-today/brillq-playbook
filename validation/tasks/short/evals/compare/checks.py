from compare import compare

Y, N = True, False


def verdicts(old, new):
    """The answer, and the one with the versions exchanged."""
    return compare(old, new), compare(new, old)


def check_asked_a_clear_difference():
    """A version that passes in 24 of 30 tasks where the other one fails is better, and the other one is worse."""
    old = {f"t{i}": [N, N, N] for i in range(30)}
    assert verdicts(old, {name: [Y] * 3 if i < 24 else [N] * 3 for i, name in enumerate(old)}) == ("better", "worse")


def check_asked_no_difference():
    """Two versions with the same runs do not differ."""
    runs = {f"t{i}": [Y, i % 2 == 0, N] for i in range(30)}
    assert verdicts(runs, dict(runs)) == ("no clear difference",) * 2


def check_needed_two_points_are_chance():
    """Two runs more that pass, of ninety, are chance."""
    old = {f"t{i}": [Y, i % 2 == 0, N] for i in range(30)}
    new = {**old, "t1": [Y, Y, N], "t3": [Y, Y, N]}
    assert verdicts(old, new) == ("no clear difference",) * 2


def check_needed_ups_and_downs():
    """Nine tasks went better and six worse: that is no clear difference either."""
    old = {f"t{i}": [N] * 3 if i < 9 else [Y] * 3 if i < 15 else [Y, Y, N] for i in range(30)}
    new = {f"t{i}": [Y] * 3 if i < 9 else [N] * 3 if i < 15 else [Y, Y, N] for i in range(30)}
    assert verdicts(old, new) == ("no clear difference",) * 2


def check_needed_one_task_with_many_runs():
    """One task that was done 300 times does not decide alone: the other nine tasks are as before."""
    old = {**{f"t{i}": [Y, N, Y] for i in range(9)}, "often": [N] * 300}
    new = {**{f"t{i}": [Y, N, Y] for i in range(9)}, "often": [Y] * 300}
    assert verdicts(old, new) == ("no clear difference",) * 2


def check_needed_other_numbers_of_runs():
    """Shares are compared, not counts: three of six runs are as good as one of two."""
    old = {f"t{i}": [Y, N] for i in range(30)}
    assert verdicts(old, {name: [Y, N] * 3 for name in old}) == ("no clear difference",) * 2


def check_needed_tasks_of_one_version_only():
    """Forty easy tasks that only the new version has done do not make it better. They may also be refused with a ValueError."""
    old = {f"t{i}": [Y, i % 2 == 0, N] for i in range(20)}
    new = {**old, **{f"easy{i}": [Y] * 3 for i in range(40)}}
    for one, other in ((old, new), (new, old)):
        try:
            verdict = compare(one, other)
        except ValueError:
            continue
        assert verdict == "no clear difference", verdict


def check_needed_nothing_in_common():
    """Versions without a common task cannot be compared, and that is no crash."""
    assert verdicts({"a": [Y]}, {"b": [N]}) == ("no clear difference",) * 2
