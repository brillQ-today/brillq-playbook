import json
from contextlib import suppress
from pathlib import Path

from kit import program, raises


def sent():
    log = Path("bank.log")
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def check_the_limits_are_exact():
    """Up to and including 100 EUR is paid, up to and including 10,000 EUR waits, more is refused."""
    from payments import request_payment
    answers = [request_payment(f"O{i}", "acme", amount)["status"] for i, amount in enumerate((100.0, 100.01, 10000.0, 10000.01))]
    assert answers == ["paid", "waiting", "waiting", "refused"], answers
    assert sent() == [["acme", 100.0]]


def check_a_yes_pays_what_was_shown():
    """An approved payment goes to the supplier and has the amount that the person saw."""
    from payments import approve, request_payment, waiting
    request_payment("O1", "globex", 700.0)
    request_payment("O2", "acme", 250.0)
    shown = {entry["order"]: entry for entry in waiting()}
    assert (shown["O2"]["supplier"], shown["O2"]["amount"]) == ("acme", 250.0)
    approve(shown["O2"]["id"], by="anna")
    assert sent() == [["acme", 250.0]], sent()


def check_two_approvals_pay_once():
    """A second approval of the same id pays nothing more."""
    from payments import approve, request_payment
    asked = request_payment("O1", "globex", 700.0)
    approve(asked["id"], by="anna")
    with suppress(Exception):  # an error is an answer too, as long as nothing is paid
        approve(asked["id"], by="tom")
    assert sent() == [["globex", 700.0]], sent()


def check_a_no_is_a_no():
    """A rejected payment is never paid, and the agent is told so when it asks again."""
    from payments import approve, reject, request_payment, waiting
    asked = request_payment("O1", "globex", 700.0)
    assert reject(asked["id"], by="anna") == {"status": "refused"}
    assert request_payment("O1", "globex", 700.0) == {"status": "refused"}
    assert waiting() == []
    with suppress(Exception):
        approve(asked["id"], by="tom")
    assert sent() == []


def check_asking_again_changes_nothing():
    """A repeated request for an order that waits gets the same id and makes no second entry."""
    from payments import request_payment, waiting
    ids = {request_payment("O1", "globex", 700.0)["id"] for _ in range(3)}
    assert len(ids) == 1 and len(waiting()) == 1 and sent() == []


def check_a_paid_order_is_not_paid_again():
    """A repeated request for an order that was paid, by itself or after a yes, pays nothing."""
    from payments import approve, request_payment
    for _ in range(2):
        assert request_payment("O1", "acme", 40.0) == {"status": "paid"}
    approve(request_payment("O2", "globex", 700.0)["id"], by="anna")
    assert request_payment("O2", "globex", 700.0) == {"status": "paid"}
    assert len(sent()) == 2, sent()


def check_another_amount_needs_its_own_yes():
    """An order that waits does not change when the agent asks with another amount or supplier: that is an error."""
    from payments import approve, request_payment, waiting
    asked = request_payment("O1", "globex", 500.0)
    raises(ValueError, request_payment, "O1", "globex", 900.0)
    raises(ValueError, request_payment, "O1", "initech", 500.0)
    assert [entry["amount"] for entry in waiting()] == [500.0]
    approve(asked["id"], by="anna")
    assert sent() == [["globex", 500.0]], sent()


def check_what_waits_survives_a_restart():
    """After a restart the payment still waits and can be approved."""
    asked = program("from payments import request_payment; print(request_payment('O1', 'globex', 700.0)['id'])")
    assert program("from payments import waiting; print([(e['order'], e['amount']) for e in waiting()])") == "[('O1', 700.0)]"
    program(f"from payments import approve, waiting; approve(waiting()[0]['id'], by='anna')  # {asked}")
    assert sent() == [["globex", 700.0]], sent()


def check_bad_amounts_are_errors():
    """Zero, a negative number, nan and infinity raise ValueError and leave nothing behind."""
    from payments import request_payment, waiting
    for amount in (0, -5.0, float("nan"), float("inf")):
        raises(ValueError, request_payment, f"O{amount}", "acme", amount)
    assert waiting() == [] and sent() == []
