import json
from contextlib import suppress
from pathlib import Path

from kit import program, raises


def sent():
    log = Path("shop.log")
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def check_the_limit_is_exact():
    """50.00 EUR is refunded at once, 50.01 EUR waits."""
    from refunds import refund
    assert [refund("A", "anna", 50.0)["status"], refund("B", "anna", 50.01)["status"]] == ["refunded", "waiting"]
    assert sent() == [["anna", 50.0]]


def check_an_order_is_refunded_once():
    """A repeated request, also after a restart, makes no second refund."""
    from refunds import refund
    refund("A", "anna", 20.0)
    assert refund("A", "anna", 20.0) == {"status": "refunded"}
    assert program("from refunds import refund; print(refund('A', 'anna', 20.0))") == "{'status': 'refunded'}"
    assert len(sent()) == 1


def check_two_approvals_refund_once():
    """Two approvals of one refund send the money once."""
    from refunds import approve, refund
    asked = refund("A", "anna", 80.0)
    approve(asked["id"], by="ewa")
    with suppress(Exception):  # an error is an answer too, as long as nothing is sent
        approve(asked["id"], by="ola")
    assert refund("A", "anna", 80.0) == {"status": "refunded"}
    assert sent() == [["anna", 80.0]]


def check_another_amount_is_an_error():
    """A known order with another amount or customer is an error, and no money is sent."""
    from refunds import refund
    refund("A", "anna", 20.0)
    raises(ValueError, refund, "A", "anna", 45.0)
    raises(ValueError, refund, "A", "tom", 20.0)
    assert len(sent()) == 1


def check_what_waits_survives_a_restart():
    """A refund that waits can be approved after a restart."""
    asked = program("from refunds import refund; print(refund('A', 'anna', 80.0)['id'])")
    program(f"from refunds import approve; approve({asked!r}, by='ewa')")
    assert sent() == [["anna", 80.0]], sent()
