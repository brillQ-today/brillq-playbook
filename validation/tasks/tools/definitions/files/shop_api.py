"""The order system. Every function raises ValueError when an argument has the wrong form."""

import re
from datetime import date

PAGE = 20
STATES = {"open", "packed", "sent", "delivered", "cancelled"}
REASONS = {"changed_mind", "too_slow", "ordered_by_mistake", "other"}
CARRIERS = {"dhl", "dpd", "ups"}
MOST = 50_000


def _customer(text):
    if not isinstance(text, str) or not re.fullmatch(r"C[0-9]{6}", text):
        raise ValueError("a customer number looks like C004711")


def _order(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{5}", text):
        raise ValueError("an order number looks like 2026-00042")


def _day(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("a day looks like 2026-05-31")
    date.fromisoformat(text)


def _one_of(value, allowed):
    if value not in allowed:
        raise ValueError(f"one of {', '.join(sorted(allowed))}")


def _whole(number, least, most):
    if type(number) is not int or not least <= number <= most:
        raise ValueError(f"a whole number from {least} to {most}")


def orders(customer, state=None, first=None, last=None, page=1):
    """The orders of a customer, the youngest first, 20 to a page."""
    _customer(customer)
    if state is not None:
        _one_of(state, STATES)
    for day in (first, last):
        if day is not None:
            _day(day)
    _whole(page, 1, 500)
    return {"orders": [], "page": page, "pages": 0}


def order(number):
    """One order with its items, its address and its state."""
    _order(number)
    return {"order": number}


def cancel(number, reason):
    """Cancels an order for good. An order that is cancelled already stays as it is."""
    _order(number)
    _one_of(reason, REASONS)
    return {"order": number, "state": "cancelled"}


def refund(number, cents, currency="EUR"):
    """Sends money back to the customer: a part of the order or all of it. Each call sends money."""
    _order(number)
    _whole(cents, 1, MOST)
    _one_of(currency, {"EUR", "PLN", "SEK"})
    return {"order": number, "refunded": cents}


def label(number, carrier="dhl"):
    """The label for a return. A second call gives the same label. Labels that are not used cost nothing and expire."""
    _order(number)
    _one_of(carrier, CARRIERS)
    return {"order": number, "label": f"https://labels.example/{number}"}
