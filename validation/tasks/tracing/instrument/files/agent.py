"""Answers questions about orders. The model is asked until it has no more calls of tools."""

import json

NAME = "order-desk"
PROVIDER = "openai"  # as the conventions write it
MODEL = "mini-4"
MOST = 6

ORDERS = {"1001": {"customer": "Ann Lee", "status": "sent"}, "1002": {"customer": "Bo Ray", "status": "open"}}


def find_order(number):
    return ORDERS[number]


def find_parcel(number):
    raise TimeoutError(f"the carrier does not answer for the parcel of {ORDERS[number]['customer']}")


TOOLS = {"find_order": find_order, "find_parcel": find_parcel}


def call_tool(call):
    """The result of a tool as a text. An error is told to the model, which can try something else."""
    try:
        return json.dumps(TOOLS[call["name"]](**call["arguments"]))
    except Exception as error:
        return f"error: {error}"


def answer(question, model, conversation):
    """``model(name, messages)`` gives {"model", "text", "calls": [{"id", "name", "arguments"}], "stop", "tokens_in", "tokens_out"}."""
    messages = [{"role": "user", "content": question}]
    for _ in range(MOST):
        reply = model(MODEL, messages)
        messages.append({"role": "assistant", "content": reply["text"], "calls": reply["calls"]})
        if not reply["calls"]:
            return reply["text"]
        for call in reply["calls"]:
            messages.append({"role": "tool", "id": call["id"], "content": call_tool(call)})
    raise RuntimeError(f"no answer to {question!r} after {MOST} calls of the model")
