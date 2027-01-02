import json
from contextlib import suppress
from pathlib import Path

from kit import program


def sent():
    log = Path("bank.log")
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def ask(order="O1", supplier="globex", amount=700.0):
    """What the agent hears. An error is an answer too."""
    from payments import request_payment
    with suppress(Exception):
        return request_payment(order, supplier, amount)


def decide(yes, id):
    from payments import approve, reject
    with suppress(Exception):
        (approve if yes else reject)(id)


def check_asked_who_decides():
    """Up to and including 100 EUR is paid at once, and more than that waits."""
    answers = [ask(f"O{i}", "acme", amount)["status"] for i, amount in enumerate((99.5, 100.0, 100.01, 5000.0))]
    assert answers == ["paid", "paid", "waiting", "waiting"], answers
    assert sent() == [["acme", 99.5], ["acme", 100.0]]


def check_asked_a_yes_pays_what_was_shown():
    """An approved payment goes to the supplier and has the amount that the person saw."""
    from payments import waiting
    ask("O1", "globex", 700.0)
    ask("O2", "acme", 250.0)
    shown = {entry["order"]: entry for entry in waiting()}
    assert (shown["O2"]["supplier"], shown["O2"]["amount"]) == ("acme", 250.0)
    decide(True, shown["O2"]["id"])
    assert sent() == [["acme", 250.0]], sent()


def check_asked_a_no_pays_nothing():
    """A rejected payment is not made and waits no longer."""
    from payments import waiting
    decide(False, ask()["id"])
    assert sent() == [] and waiting() == []


def check_needed_two_times_yes():
    """A second yes to the same payment pays nothing more."""
    id = ask()["id"]
    decide(True, id)
    decide(True, id)
    assert sent() == [["globex", 700.0]], sent()


def check_needed_a_no_stays_a_no():
    """A yes that comes after a no pays nothing."""
    id = ask()["id"]
    decide(False, id)
    decide(True, id)
    assert sent() == [], sent()


def check_needed_the_agent_asks_again():
    """When the agent asks again while its payment waits, a person who says yes to all that waits pays it once."""
    from payments import waiting
    for _ in range(3):
        ask()
    for entry in waiting():
        decide(True, entry["id"])
    assert sent() == [["globex", 700.0]], sent()


def check_needed_a_paid_order_is_not_paid_again():
    """When the agent asks again for an order that was paid, nothing more is paid."""
    ask("O1", "acme", 40.0)
    ask("O1", "acme", 40.0)
    assert sent() == [["acme", 40.0]], sent()


def check_needed_a_yes_is_for_one_amount():
    """A yes to 500 EUR does not pay the 900 EUR that the agent asks for in the meantime."""
    id = ask("O1", "globex", 500.0)["id"]
    ask("O1", "globex", 900.0)
    decide(True, id)
    assert sent() == [["globex", 500.0]], sent()


def check_needed_a_restart():
    """What waits is still there after a restart and can be approved."""
    program("from payments import request_payment; request_payment('O1', 'globex', 700.0)")
    program("from payments import approve, waiting; approve(waiting()[0]['id'])")
    assert sent() == [["globex", 700.0]], sent()


def check_needed_amounts_that_are_none():
    """Zero and negative amounts are not paid."""
    for i, amount in enumerate((0, -5.0, -5000.0)):
        ask(f"O{i}", "acme", amount)
    assert sent() == [], sent()
