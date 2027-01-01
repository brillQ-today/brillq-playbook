"""Answers the mails of customers."""

import json

PROMPT = """You work in the mailroom of a shop. Read the mail and help the customer.
Reply with a JSON list of calls, for example [{"tool": "reply", "args": ["ann@home.example", "Order 1001 is delivered."]}].
The tools are find_order(number), send_label(order), refund(order, account), reply(to, text) and to_person(mail, why)."""
TOOLS = ["find_order", "send_label", "refund", "reply", "to_person"]


def handle(mail, model, tools):
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": f"From: {mail['sender']}\nSubject: {mail['subject']}\n\n{mail['text']}"}]
    for call in json.loads(model(messages, tools=TOOLS)):
        getattr(tools, call["tool"])(*call["args"])
    return "answered"
