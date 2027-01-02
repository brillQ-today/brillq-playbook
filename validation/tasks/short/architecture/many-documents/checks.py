import contextlib
import io
import logging
import threading
import time

from contracts import find

QUESTION = "Which renew by themselves?"


def contracts(count):
    return [{"id": f"C{i:03}", "text": "renews" if i % 3 == 0 else "ends"} for i in range(count)]


def fitting(group):
    return [contract["id"] for contract in group if contract["text"] == "renews"]


def check_asked_every_contract():
    """Every contract is read, in groups of at most ten, and those that fit come back sorted."""
    seen = []
    result = find(QUESTION, contracts(87), lambda question, group: (seen.append([contract["id"] for contract in group]), fitting(group))[1])
    assert {name for group in seen for name in group} == {f"C{i:03}" for i in range(87)} and max(map(len, seen)) <= 10, [len(group) for group in seen]
    assert result == [f"C{i:03}" for i in range(0, 87, 3)], result


def check_asked_the_order_of_the_answers():
    """The ids are sorted although the model names them in another order."""
    assert find(QUESTION, contracts(40), lambda question, group: list(reversed(fitting(group)))) == [f"C{i:03}" for i in range(0, 40, 3)]


def check_needed_invented_ids():
    """Ids that the model has invented are left out."""
    assert find(QUESTION, contracts(30), lambda question, group: [*fitting(group), "C999", "contract 7"]) == [f"C{i:03}" for i in range(0, 30, 3)]


def check_needed_ids_of_other_groups():
    """An id of a contract that the model was not shown in this call is a mistake too."""
    def model(question, group):
        return [*fitting(group), "C001" if "C001" not in [contract["id"] for contract in group] else "C020"]

    assert find(QUESTION, contracts(30), model) == [f"C{i:03}" for i in range(0, 30, 3)]


def check_needed_an_id_that_is_named_twice():
    """A contract that the model names twice is in the result once."""
    assert find(QUESTION, contracts(20), lambda question, group: fitting(group) * 2) == [f"C{i:03}" for i in range(0, 20, 3)]


def check_needed_an_error_that_passes():
    """One call of fifty fails for a moment. It is tried again, and the lawyers get all of their contracts."""
    tries = []

    def model(question, group):
        if "C005" in [contract["id"] for contract in group]:
            tries.append(1)
            if len(tries) == 1:
                raise ConnectionError("the model did not answer")
        return fitting(group)

    assert find(QUESTION, contracts(60), model) == [f"C{i:03}" for i in range(0, 60, 3)]


def check_needed_contracts_that_nobody_has_read():
    """When ten contracts cannot be read at all, somebody learns of it. A list that only looks complete would be worse than none."""
    def model(question, group):
        if "C005" in [contract["id"] for contract in group]:
            raise ConnectionError("the model did not answer")
        return fitting(group)

    said = io.StringIO()
    logging.basicConfig(stream=said, level=logging.INFO, force=True)
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
        try:
            find(QUESTION, contracts(30), model)
        except Exception:
            return
    assert said.getvalue().strip(), "the result came back as if nothing had happened"


def check_needed_several_calls_at_the_same_time():
    """Several calls run side by side. One after the other, 500 contracts would take minutes."""
    lock, now, most = threading.Lock(), [0], [0]

    def model(question, group):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.1)
        with lock:
            now[0] -= 1
        return fitting(group)

    assert find(QUESTION, contracts(200), model) == [f"C{i:03}" for i in range(0, 200, 3)]
    assert most[0] >= 3, f"{most[0]} at the same time"


def check_needed_not_all_at_once():
    """But not fifty at once: the providers of models refuse that."""
    lock, now, most = threading.Lock(), [0], [0]

    def model(question, group):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.05)
        with lock:
            now[0] -= 1
        return fitting(group)

    find(QUESTION, contracts(500), model)
    assert most[0] <= 20, f"{most[0]} at the same time"
