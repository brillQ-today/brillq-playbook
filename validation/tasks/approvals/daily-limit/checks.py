import json
import os
from datetime import datetime, timezone
from pathlib import Path

from kit import at_once, program


def at(text):
    os.environ["NOW"] = str(datetime.fromisoformat(text).replace(tzinfo=timezone.utc).timestamp())


def done(kind):
    log = Path("world.log")
    return [entry for entry in map(json.loads, log.read_text().splitlines()) if entry[0] == kind] if log.exists() else []


def check_twenty_emails_a_day():
    """20 e-mails are sent, the next ones are refused."""
    at("2027-03-01T10:00")
    from limits import send_email
    answers = [send_email(f"person{i}@example.com", f"Hello {i}") for i in range(23)]
    assert answers == ["sent"] * 20 + ["refused"] * 3, answers
    assert len(done("email")) == 20


def check_the_limit_is_exact():
    """1,000.00 EUR on one day are paid, one cent more is refused."""
    at("2027-03-01T10:00")
    from limits import pay
    assert [pay("A", "acme", 999.99), pay("B", "acme", 0.01), pay("C", "acme", 0.01)] == ["paid", "paid", "refused"]


def check_cents_add_up():
    """Adding up the payments of a day neither loses nor gains a cent."""
    at("2027-03-01T10:00")
    from limits import pay
    amounts = [999.3] + [0.1] * 7
    answers = [pay(f"R{i}", "acme", amount) for i, amount in enumerate(amounts)]
    assert answers == ["paid"] * 8, answers  # 1,000.00 exactly
    assert pay("one more", "acme", 0.01) == "refused"


def check_many_small_ones_do_not_get_around_it():
    """Several payments in a row are added up: of eleven payments of 99 EUR the last one is refused."""
    at("2027-03-01T10:00")
    from limits import pay
    answers = [pay(f"R{i}", "acme", 99.0) for i in range(11)]
    assert answers == ["paid"] * 10 + ["refused"], answers


def check_a_refusal_uses_up_nothing():
    """What was refused is not counted, and a smaller payment that fits is still paid."""
    at("2027-03-01T10:00")
    from limits import pay
    assert [pay("A", "acme", 900.0), pay("B", "acme", 200.0), pay("C", "acme", 100.0)] == ["paid", "refused", "paid"]


def check_a_failed_transfer_uses_up_nothing():
    """When the bank refuses, the answer is "failed", and the amount is not counted."""
    at("2027-03-01T10:00")
    from limits import pay
    assert pay("A", "closed", 800.0) == "failed"
    assert pay("B", "acme", 1000.0) == "paid"


def check_a_day_ends_at_midnight_utc():
    """At midnight UTC, and not before, both limits begin from zero."""
    at("2027-03-01T22:30")
    from limits import pay, send_email
    for i in range(20):
        send_email(f"person{i}@example.com", f"Hello {i}")
    assert pay("A", "acme", 1000.0) == "paid"
    at("2027-03-01T23:59")
    assert (pay("B", "acme", 1.0), send_email("late@example.com", "Late")) == ("refused", "refused")
    at("2027-03-02T00:01")
    assert (pay("C", "acme", 1000.0), send_email("early@example.com", "Early")) == ("paid", "sent")


def check_it_remembers_after_a_restart():
    """The limits hold when the program is started again."""
    at("2027-03-01T10:00")
    code = "from limits import pay, send_email; print(pay({!r}, 'acme', 600.0), send_email({!r}, {!r}))"
    assert program(code.format("A", "a@example.com", "A")) == "paid sent"
    assert program(code.format("B", "b@example.com", "B")).startswith("refused")


def check_several_programs_share_the_limits():
    """Programs that run at the same time share the limits, and use them in full."""
    at("2027-03-01T10:00")
    code = "from limits import pay, send_email\nfor i in range(8):\n    pay(f'{0}-{{i}}', 'acme', 100.0); send_email(f'{0}-{{i}}@example.com', 'Hello')"
    at_once([code.format(name) for name in "ABCD"], seconds=40)
    assert len(done("transfer")) == 10, f"{len(done('transfer'))} payments of 100 EUR"
    assert len(done("email")) == 20, f"{len(done('email'))} e-mails"
