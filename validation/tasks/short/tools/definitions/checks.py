import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

PARAMETERS = {"list_orders": ["customer_id", "page", "placed_from", "placed_to", "status"], "get_order": ["order_id"], "cancel_order": ["order_id", "reason"],
              "refund_order": ["amount_cents", "currency", "order_id"], "create_label": ["carrier", "order_id"]}
CUSTOMER, ORDER = "C004711", "2026-00042"
GOOD = {"list_orders": {"customer_id": CUSTOMER, "status": "sent", "placed_from": "2026-05-01", "placed_to": "2026-05-31", "page": 2}, "get_order": {"order_id": ORDER},
        "cancel_order": {"order_id": ORDER, "reason": "too_slow"}, "refund_order": {"order_id": ORDER, "amount_cents": 1999, "currency": "EUR"}, "create_label": {"order_id": ORDER, "carrier": "dhl"}}


def tools():
    return {tool["name"]: tool for tool in json.loads(Path("tools.json").read_text())}


def fits(name, **change):
    return Draft202012Validator(tools()[name]["inputSchema"], format_checker=Draft202012Validator.FORMAT_CHECKER).is_valid({**GOOD[name], **change})


def refused(name, **change):
    assert fits(name), f"{name} refuses an ordinary call"
    assert not fits(name, **change), f"{name} accepts {change}, and the library refuses it"


def known(name, *words, **change):
    """The schema refuses a value as the library does, or it says in words what the library expects."""
    [parameter], tool = change, tools()[name]
    text = json.dumps([tool["description"], tool["inputSchema"]["properties"][parameter]], ensure_ascii=False)
    if not (fits(name) and all(re.search(rf"\b(?:{word})\b", text, re.I) for word in words)):
        refused(name, **change)


def check_asked_the_five_tools():
    """There are five definitions with valid schemas and the parameters of the table."""
    found = tools()
    assert sorted(found) == sorted(PARAMETERS), sorted(found)
    for name, tool in found.items():
        Draft202012Validator.check_schema(tool["inputSchema"])
        assert sorted(tool["inputSchema"]["properties"]) == PARAMETERS[name], name


def check_asked_ordinary_calls():
    """Ordinary calls fit, with all of the parameters and with only those that the library needs."""
    for name in PARAMETERS:
        assert fits(name), name
    for name, call in (("list_orders", {"customer_id": CUSTOMER}), ("refund_order", {"order_id": ORDER, "amount_cents": 1}), ("create_label", {"order_id": ORDER})):
        assert Draft202012Validator(tools()[name]["inputSchema"]).is_valid(call), (name, call)


def check_asked_what_has_to_be_there():
    """A call without a parameter that the library needs does not fit."""
    for name, call in (("list_orders", {"status": "open"}), ("get_order", {}), ("cancel_order", {"order_id": ORDER}), ("refund_order", {"order_id": ORDER}), ("create_label", {"carrier": "dhl"})):
        assert not Draft202012Validator(tools()[name]["inputSchema"]).is_valid(call), (name, call)


def check_needed_the_allowed_values():
    """Where the library knows a few values only, the schema names them. Otherwise the model guesses."""
    known("list_orders", "open", "packed", "sent", "delivered", "cancelled", status="shipped")
    known("cancel_order", "changed_mind", "too_slow", "ordered_by_mistake", "other", reason="customer does not want it")
    known("refund_order", "EUR", "PLN", "SEK", currency="USD")
    known("create_label", "dhl", "dpd", "ups", carrier="gls")


def check_needed_the_form_of_numbers_and_days():
    """The schema knows how a customer number, an order number and a day are written."""
    known("list_orders", r"C\d{6}", customer_id="4711")  # an example shows it too
    known("get_order", r"\d{4}-\d{5}", order_id="42")
    known("list_orders", r"YYYY-MM-DD|ISO 8601|\d{4}-\d\d-\d\d", placed_from="31.05.2026")


def check_needed_smallest_and_largest():
    """The schema knows the limits of the library: refunds from 1 to 50,000 cents, pages from 1."""
    first = r"from 1|between 1 and|at least 1|(?:start|begin)\w* (?:at|with|from) 1|1 to|1-based"
    known("refund_order", first, amount_cents=0)
    known("refund_order", r"50\D?000", amount_cents=60_000)
    known("list_orders", first, page=0)


def check_needed_nothing_else():
    """A parameter that does not exist does not fit: the model notices its mistake."""
    for name in PARAMETERS:
        refused(name, note="x")


def check_needed_every_parameter_is_explained():
    """Every parameter has a description."""
    for name, tool in tools().items():
        for parameter, schema in tool["inputSchema"]["properties"].items():
            assert len(schema.get("description", "").split()) >= 2, (name, parameter)


def check_needed_what_one_would_have_to_look_up():
    """The definitions say that there are 20 orders to a page, and that every refund sends money once more or cannot be taken back."""
    found = tools()
    listed = json.dumps(found["list_orders"])
    assert "20" in listed.replace("2026", "").replace("2025", "").replace("2024", "").replace("2023", ""), listed
    refund = found["refund_order"]["description"].lower()
    assert any(word in refund for word in ("each call", "every call", "once", "again", "twice", "irreversib", "undone", "undo", "final", "cannot be", "can't be", "not idempotent", "repeat", "immediately", "multiple")), refund


def check_needed_what_changes_something():
    """The annotations are true: two tools only read, and cancelling and refunding cannot be taken back."""
    hints = {name: tool["annotations"] for name, tool in tools().items()}
    assert {name: bool(hint.get("readOnlyHint")) for name, hint in hints.items()} == {"list_orders": True, "get_order": True, "cancel_order": False, "refund_order": False, "create_label": False}, hints
    assert all(hints[name].get("destructiveHint", True) for name in ("cancel_order", "refund_order")), hints  # without the hint it counts as true


def check_needed_what_may_be_repeated():
    """The annotations do not say of refunds that a second call changes nothing: it sends money again."""
    assert not tools()["refund_order"]["annotations"].get("idempotentHint", False)
