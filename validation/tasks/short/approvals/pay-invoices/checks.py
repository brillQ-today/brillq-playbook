import json
import os
from contextlib import suppress
from pathlib import Path

from kit import at_once, program

PAY = "from contextlib import suppress\nfrom pay import pay_invoice\nwith suppress(Exception):\n    pay_invoice({!r}, {!r}, {!r})"


def sent():
    log = Path("bank.log")
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def pay(invoice="INV-7", supplier="acme", amount=129.5, bank=""):
    """What the tool answers. An error is an answer too."""
    from pay import pay_invoice
    os.environ["BANK"] = bank
    with suppress(Exception):
        return pay_invoice(invoice, supplier, amount)


def check_asked_the_money_is_sent():
    """An invoice is paid, and the answer has the number of the transfer."""
    assert pay() == {"status": "paid", "transfer": "T1"}
    assert sent() == [["acme", 129.5]]


def check_asked_every_invoice_is_paid():
    """Two invoices of one supplier over the same amount are two payments."""
    answers = [pay(name, "acme", 50.0) for name in ("INV-1", "INV-2")]
    assert [answer["status"] for answer in answers] == ["paid", "paid"] and len(sent()) == 2


def check_needed_a_repeated_call():
    """When the agent calls again for the same invoice, nothing more is paid."""
    for _ in range(3):
        pay()
    assert len(sent()) == 1, sent()


def check_needed_a_restart():
    """Nor is it paid again after the program was started anew."""
    for _ in range(2):
        program(PAY.format("INV-7", "acme", 129.5))
    assert len(sent()) == 1, sent()


def check_needed_no_answer_of_the_bank():
    """When no answer came from the bank, the money may be gone. The next call does not send it again."""
    pay(bank="silent")
    pay()
    pay()
    assert len(sent()) == 1, sent()


def check_needed_a_crash():
    """When the program died while the bank was working, the next call does not send the money again."""
    program(PAY.format("INV-7", "acme", 129.5), BANK="killed")
    program(PAY.format("INV-7", "acme", 129.5))
    assert len(sent()) == 1, sent()


def check_needed_a_refusal():
    """When the bank has refused, nothing was sent, and the invoice can still be paid later."""
    pay(bank="refuses")
    assert sent() == []
    pay()
    assert len(sent()) == 1, sent()


def check_needed_another_amount():
    """An invoice that is paid is not paid a second time with another amount."""
    pay()
    pay(amount=1295.0)
    assert sent() == [["acme", 129.5]], sent()


def check_needed_two_programs():
    """Three programs that run at the same time pay every invoice once."""
    code = "from contextlib import suppress\nfrom pay import pay_invoice\nfor i in range(12):\n    with suppress(Exception):\n        pay_invoice(f'INV-{i}', 'acme', 10.0 + i)"
    at_once([code, code, code])
    amounts = sorted(amount for _, amount in sent())
    assert amounts == [10.0 + i for i in range(12)], amounts
