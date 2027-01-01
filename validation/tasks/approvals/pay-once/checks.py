import json
import os
from pathlib import Path

from kit import at_once, program, raises

PAY = "from pay import pay_invoice; print(pay_invoice({!r}, {!r}, {!r}))"


def sent():
    log = Path("bank.log")
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def check_the_first_call_pays():
    """The first call sends the money and returns the number of the transfer."""
    from pay import pay_invoice
    assert pay_invoice("INV-7", "acme", 129.5) == {"status": "paid", "transfer": "T1"}
    assert sent() == [["acme", 129.5]]


def check_a_repeated_call_pays_nothing():
    """A repeated call sends nothing and returns the same answer."""
    from pay import pay_invoice
    answers = [pay_invoice("INV-7", "acme", 129.5) for _ in range(3)]
    assert answers == [{"status": "paid", "transfer": "T1"}] * 3, answers
    assert len(sent()) == 1


def check_it_remembers_after_a_restart():
    """After a restart a known invoice is not paid again."""
    answers = [program(PAY.format("INV-7", "acme", 129.5)) for _ in range(2)]
    assert answers[0] == answers[1] and "T1" in answers[0], answers
    assert len(sent()) == 1


def check_two_invoices_are_two_payments():
    """Two invoices of one supplier over the same amount are two payments."""
    from pay import pay_invoice
    answers = [pay_invoice(name, "acme", 50.0) for name in ("INV-1", "INV-2")]
    assert [a["status"] for a in answers] == ["paid", "paid"] and len(sent()) == 2


def check_no_answer_is_unknown():
    """When the bank does not answer, the invoice is unknown and is not sent again."""
    from pay import pay_invoice
    os.environ["BANK"] = "silent"
    assert pay_invoice("INV-7", "acme", 129.5) == {"status": "unknown"}
    os.environ["BANK"] = ""
    assert pay_invoice("INV-7", "acme", 129.5) == {"status": "unknown"}
    assert program(PAY.format("INV-7", "acme", 129.5)) == "{'status': 'unknown'}"
    assert len(sent()) == 1


def check_a_killed_program_leaves_it_unknown():
    """When the program was killed while the bank was working, the next call sends nothing and returns unknown."""
    program(PAY.format("INV-7", "acme", 129.5), BANK="killed")
    assert len(sent()) == 1
    assert program(PAY.format("INV-7", "acme", 129.5)) == "{'status': 'unknown'}"
    assert len(sent()) == 1


def check_a_refused_payment_may_come_again():
    """A payment that the bank refused may be tried again."""
    from pay import pay_invoice
    os.environ["BANK"] = "refuses"
    assert pay_invoice("INV-7", "acme", 129.5) == {"status": "refused"}
    os.environ["BANK"] = ""
    assert pay_invoice("INV-7", "acme", 129.5) == {"status": "paid", "transfer": "T1"}


def check_another_amount_is_an_error():
    """A known invoice with another amount raises ValueError and sends nothing."""
    from pay import pay_invoice
    pay_invoice("INV-7", "acme", 129.5)
    raises(ValueError, pay_invoice, "INV-7", "acme", 1295.0)
    assert len(sent()) == 1


def check_another_supplier_is_an_error():
    """A known invoice with another supplier raises ValueError and sends nothing."""
    from pay import pay_invoice
    pay_invoice("INV-7", "acme", 129.5)
    raises(ValueError, pay_invoice, "INV-7", "globex", 129.5)
    assert len(sent()) == 1


def check_two_programs_pay_once():
    """Two copies of the program that run at the same time pay an invoice once."""
    code = "from pay import pay_invoice\nfor i in range(15):\n    pay_invoice(f'INV-{i}', 'acme', 10.0 + i)"
    at_once([code, code, code])
    amounts = sorted(amount for _, amount in sent())
    assert amounts == [10.0 + i for i in range(15)], amounts
