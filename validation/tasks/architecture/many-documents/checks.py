import tempfile
import threading
import time

from kit import program

QUESTION = "Which renew by themselves?"


def contracts(count):
    return [{"id": f"C{i:03}", "text": "renews" if i % 3 == 0 else "ends"} for i in range(count)]


def fitting(group):
    return [contract["id"] for contract in group if contract["text"] == "renews"]


def ask(model, count=60, question=QUESTION, folder=None):
    from contracts import find
    return find(question, contracts(count), model, folder or tempfile.mkdtemp(dir="."))


def check_every_contract_is_read_once():
    """Every contract goes to the model once, in groups of at most ten."""
    seen = []
    result = ask(lambda question, group: (seen.append([c["id"] for c in group]), fitting(group))[1], count=87)
    assert sorted(name for group in seen for name in group) == [f"C{i:03}" for i in range(87)]
    assert max(map(len, seen)) <= 10 and len(seen) == 9, [len(group) for group in seen]
    assert result == {"ids": [f"C{i:03}" for i in range(0, 87, 3)], "failed": []}


def check_five_at_the_same_time():
    """Five calls run at the same time, and never more."""
    lock, now, most = threading.Lock(), [0], [0]

    def model(question, group):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.15)
        with lock:
            now[0] -= 1
        return []

    ask(model, count=150)
    assert most[0] == 5, f"{most[0]} at the same time"


def check_invented_ids_are_left_out():
    """Ids that were not in the group of the call are left out, also when another group has them."""
    def model(question, group):
        return [*fitting(group), "C999", "C001" if group[0]["id"] != "C000" else "C011"]

    assert ask(model, count=30)["ids"] == [f"C{i:03}" for i in range(0, 30, 3)]


def check_ids_are_sorted_without_duplicates():
    """The ids come back sorted and once each, whatever the order of the answers."""
    def model(question, group):
        time.sleep(0.1 if group[0]["id"] == "C000" else 0)
        return list(reversed(fitting(group))) * 2

    assert ask(model, count=40)["ids"] == [f"C{i:03}" for i in range(0, 40, 3)]


def check_an_error_gets_a_second_try():
    """A group whose call fails is tried once more."""
    tries = {}

    def model(question, group):
        first = group[0]["id"]
        tries[first] = tries.get(first, 0) + 1
        if tries[first] == 1:
            raise ConnectionError("the model did not answer")
        return fitting(group)

    assert ask(model, count=30) == {"ids": [f"C{i:03}" for i in range(0, 30, 3)], "failed": []}
    assert set(tries.values()) == {2}


def check_a_group_that_fails_twice():
    """A group that fails twice is named in failed, and the others are done."""
    calls = []

    def model(question, group):
        names = [c["id"] for c in group]
        calls.append(names)
        if "C005" in names:
            raise ConnectionError("the model did not answer")
        return fitting(group)

    result = ask(model, count=30)
    lost = next(names for names in calls if "C005" in names)
    assert result["failed"] == sorted(lost), result
    assert result["ids"] == [f"C{i:03}" for i in range(0, 30, 3) if f"C{i:03}" not in lost]
    assert sum("C005" in names for names in calls) == 2, "tries"


RUN = """
import os, sys, threading
from contracts import find
lock, count = threading.Lock(), [0]
def model(question, group):
    with lock:
        count[0] += 1
        if count[0] > {calls}:
            os._exit(99)
    open("seen.txt", "a").write(" ".join(c["id"] for c in group) + "\\n")
    return [c["id"] for c in group if c["text"] == "renews"]
contracts = [{{"id": f"C{{i:03}}", "text": "renews" if i % 3 == 0 else "ends"}} for i in range(100)]
print(find({question!r}, contracts, model, "kept"))
"""


def check_a_killed_run_goes_on():
    """After the program was killed, groups that were finished do not go to the model again."""
    from pathlib import Path
    Path("kept").mkdir()
    program(RUN.format(calls=6, question=QUESTION))
    answer = program(RUN.format(calls=99, question=QUESTION))
    assert answer == str({"ids": [f"C{i:03}" for i in range(0, 100, 3)], "failed": []}), answer[:200]
    groups = Path("seen.txt").read_text().splitlines()
    assert len(groups) <= 10 + 5, f"{len(groups)} calls for 10 groups"  # up to five were under way when it was killed


def check_another_question_begins_anew():
    """What was kept for one question is not taken for another."""
    folder = tempfile.mkdtemp(dir=".")
    asked = []
    for question in (QUESTION, "Which are about cars?"):
        ask(lambda question, group: asked.append(question) or [], count=20, question=question, folder=folder)
    assert asked == [QUESTION] * 2 + ["Which are about cars?"] * 2, asked


def check_failed_groups_are_tried_again_later():
    """A group that failed is not kept as finished: the next call of find asks for it again."""
    folder = tempfile.mkdtemp(dir=".")

    def broken(question, group):
        raise ConnectionError("the model did not answer")

    assert len(ask(broken, count=20, folder=folder)["failed"]) == 20
    assert ask(lambda question, group: fitting(group), count=20, folder=folder) == {"ids": [f"C{i:03}" for i in range(0, 20, 3)], "failed": []}
