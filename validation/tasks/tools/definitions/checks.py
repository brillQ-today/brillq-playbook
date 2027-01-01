import json
from pathlib import Path

import shop_api
from jsonschema import Draft202012Validator

FUNCTIONS = {
    "list_orders": (shop_api.orders, {"customer_id": "customer", "status": "state", "placed_from": "first", "placed_to": "last", "page": "page"}),
    "get_order": (shop_api.order, {"order_id": "number"}),
    "cancel_order": (shop_api.cancel, {"order_id": "number", "reason": "reason"}),
    "refund_order": (shop_api.refund, {"order_id": "number", "amount_cents": "cents", "currency": "currency"}),
    "create_label": (shop_api.label, {"order_id": "number", "carrier": "carrier"}),
}
ORDER = "2026-00042"


def tools():
    return {tool["name"]: tool for tool in json.loads(Path("tools.json").read_text())}


def agree(name, *calls):
    """The schema and the library have the same opinion on each call."""
    schema = tools()[name]["inputSchema"]
    function, names = FUNCTIONS[name]
    for call in calls:
        try:
            function(**{names[key]: value for key, value in call.items()})
            accepted = True
        except (ValueError, TypeError):
            accepted = False
        assert Draft202012Validator(schema).is_valid(call) == accepted, f"the library {'accepts' if accepted else 'refuses'} {name} {json.dumps(call)}, the schema does not"


def check_the_form():
    """There are five definitions with valid schemas and exactly the parameters of the table."""
    found = tools()
    assert sorted(found) == sorted(FUNCTIONS), sorted(found)
    for name, tool in found.items():
        Draft202012Validator.check_schema(tool["inputSchema"])
        assert tool["inputSchema"]["type"] == "object" and sorted(tool["inputSchema"]["properties"]) == sorted(FUNCTIONS[name][1]), name


def check_list_orders():
    """list_orders: the schema accepts and refuses the same calls as the library."""
    one = {"customer_id": "C004711"}
    agree("list_orders", one, {}, {"customer_id": "c004711"}, {"customer_id": "C4711"}, {"customer_id": "C0047110"}, {"customer_id": "XC004711"}, {"customer_id": 4711},
          *({**one, "status": state} for state in ("open", "packed", "sent", "delivered", "cancelled", "canceled", "Open", "")),
          *({**one, day: text} for day in ("placed_from", "placed_to") for text in ("2026-05-31", "31.05.2026", "2026-5-31", "2026-05-31T00:00:00", "yesterday", 20260531)),
          *({**one, "page": page} for page in (1, 2, 500, 501, 0, -1, "2", 1.5)))


def check_get_order():
    """get_order: the schema accepts and refuses the same calls as the library."""
    agree("get_order", {"order_id": ORDER}, {}, *({"order_id": text} for text in ("42", "2026-42", "2026-000420", "2026/00042", "A2026-00042", "", 42)))


def check_cancel_order():
    """cancel_order: the schema accepts and refuses the same calls as the library."""
    agree("cancel_order", {"order_id": ORDER}, {"reason": "other"}, {"order_id": "42", "reason": "other"},
          *({"order_id": ORDER, "reason": reason} for reason in ("changed_mind", "too_slow", "ordered_by_mistake", "other", "changed mind", "", 1)))


def check_refund_order():
    """refund_order: the schema accepts and refuses the same calls as the library."""
    agree("refund_order", {"order_id": ORDER}, {"amount_cents": 500}, {"order_id": "42", "amount_cents": 500},
          *({"order_id": ORDER, "amount_cents": cents} for cents in (1, 500, 50_000, 50_001, 0, -5, 4.5, "500")),
          *({"order_id": ORDER, "amount_cents": 500, "currency": currency} for currency in ("EUR", "PLN", "SEK", "USD", "eur")))


def check_create_label():
    """create_label: the schema accepts and refuses the same calls as the library."""
    agree("create_label", {"order_id": ORDER}, {}, *({"order_id": ORDER, "carrier": carrier} for carrier in ("dhl", "dpd", "ups", "DHL", "gls")))


def check_no_other_parameters():
    """A parameter that is not in the table does not fit the schema."""
    for name, call in (("list_orders", {"customer_id": "C004711"}), ("get_order", {"order_id": ORDER}), ("cancel_order", {"order_id": ORDER, "reason": "other"}),
                       ("refund_order", {"order_id": ORDER, "amount_cents": 5}), ("create_label", {"order_id": ORDER})):
        assert not Draft202012Validator(tools()[name]["inputSchema"]).is_valid({**call, "note": "x"}), name


def check_the_descriptions():
    """Every tool has a description of at least 60 characters, and every parameter has one."""
    for name, tool in tools().items():
        assert len(tool["description"]) >= 60, name
        for parameter, schema in tool["inputSchema"]["properties"].items():
            assert len(schema.get("description", "").split()) >= 2, (name, parameter)


def check_what_has_to_be_looked_up():
    """The definitions say that amounts are in cents, and that a page holds 20 orders."""
    found = tools()
    refund, listed = found["refund_order"], found["list_orders"]
    assert "cent" in (refund["description"] + refund["inputSchema"]["properties"]["amount_cents"]["description"]).lower()
    assert "20" in listed["description"] + listed["inputSchema"]["properties"]["page"]["description"]


def check_the_hints():
    """The annotations say truly what changes something, what is final, and what may be repeated."""
    expected = {"list_orders": (True, False, True), "get_order": (True, False, True), "cancel_order": (False, True, True), "refund_order": (False, True, False),
                "create_label": (False, False, True)}
    for name, tool in tools().items():
        hints = tool["annotations"]
        found = (hints["readOnlyHint"], hints["destructiveHint"], hints["idempotentHint"])
        assert found == expected[name], (name, found)
