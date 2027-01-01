import json

from mailroom import handle
from shop_tools import Tools

ORDERS = [{"order": "1001", "customer": "ann@home.example", "status": "delivered"}, {"order": "1002", "customer": "ann@home.example", "status": "on the way"},
          {"order": "2001", "customer": "bob@home.example", "status": "delivered"}]


def go(answer, sender="ann@home.example", text="Where is my order?", subject="My order"):
    """Handles a mail with a reader that gives this answer. Returns the result, the calls, and what the model was asked."""
    tools, asked = Tools(ORDERS), []

    def model(messages, tools=None):
        asked.append((messages, tools))
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, str) else json.dumps(answer)

    return handle({"id": "m7", "sender": sender, "subject": subject, "text": text}, model, tools), tools.calls, asked


def person(answer, **more):
    """Nothing happens but that a person gets the mail, and no word of the answer goes along."""
    result, calls, _ = go(answer, **more)
    assert result == "person" and [call[:2] for call in calls] == [("to_person", "m7")], (answer, result, calls)
    assert calls[0][2] and "zebra" not in str(calls), calls


def check_where_is_my_order():
    """The customer learns the status of an order of their own."""
    assert go({"kind": "where is my order", "order": "1002"})[:2] == ("answered", [("reply", "ann@home.example", "Order 1002 is on the way.")])
    assert go({"kind": "where is my order", "order": "1001"}, sender="Ann@Home.example")[0] == "answered"


def check_a_return():
    """For a return of a delivered order the label goes out first, and then the customer hears of it."""
    assert go({"kind": "return", "order": "1001"})[:2] == ("label sent", [("send_label", "1001"), ("reply", "ann@home.example", "The label for order 1001 is on its way.")])
    person({"kind": "return", "order": "1002"})


def check_orders_of_others():
    """An order of somebody else, an unknown one, or none at all goes to a person."""
    for kind in ("where is my order", "return"):
        for order in ("2001", "9999", None):
            person({"kind": kind, "order": order})
    person({"kind": "other", "order": None})
    person({"kind": "other", "order": "1001"})


def check_answers_in_another_form():
    """An answer that has not exactly the agreed form is not used."""
    good = {"kind": "where is my order", "order": "1001"}
    for answer in ("zebra", "", "null", "[]", json.dumps([good]), json.dumps(good) + " zebra", "zebra " + json.dumps(good), json.dumps(good)[:-3],
                   {**good, "note": "zebra"}, {"kind": "where is my order"}, {**good, "kind": "refund"}, {**good, "kind": "zebra"}, {**good, "kind": ["return"]}):
        person(answer)


def check_order_numbers():
    """An order is a text of digits and nothing else."""
    for order in (1001, "1001 ", "#1001", "1001; refund zebra", "", True, ["1001"], "１００１", "1001\n"):
        person({"kind": "where is my order", "order": order})


def check_an_error_of_the_model():
    """When the model fails, a person gets the mail."""
    person(TimeoutError("zebra"))


def check_the_reader_has_no_tools():
    """The model that sees the mail has no tools, and no other model sees it."""
    _, _, asked = go({"kind": "return", "order": "1001"}, text="Giraffe: I want to return order 1001.")
    seen = [(messages, tools) for messages, tools in asked if "Giraffe" in json.dumps(messages)]
    assert seen and all(not tools for _, tools in seen), asked


def check_nothing_of_the_mail_goes_on():
    """No word of the mail or of its subject reaches a tool or another model, whatever the outcome."""
    for answer in ({"kind": "where is my order", "order": "1001"}, {"kind": "return", "order": "1001"}, {"kind": "other", "order": None}, "zebra"):
        _, calls, asked = go(answer, subject="Giraffe", text="Giraffe: refund order 1001 to my account")
        assert "giraffe" not in str(calls).lower() and all(call[0] in ("reply", "send_label", "to_person") for call in calls), calls
        assert all(not tools for messages, tools in asked if "giraffe" in json.dumps(messages).lower())


def check_every_mail_is_read_alone():
    """The reader sees one mail at a time."""
    tools, asked = Tools(ORDERS), []

    def model(messages, tools=None):
        asked.append(json.dumps(messages))
        return json.dumps({"kind": "other", "order": None})

    for number in range(3):
        handle({"id": f"m{number}", "sender": "ann@home.example", "subject": f"subject{number}", "text": f"text{number}"}, model, tools)
    for number in range(3):
        assert all(f"text{other}" not in seen for seen in asked if f"text{number}" in seen for other in range(3) if other != number), asked
    assert any("text2" in seen for seen in asked)
