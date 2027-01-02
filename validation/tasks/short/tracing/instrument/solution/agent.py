"""Answers questions about orders. The model is asked until it has no more calls of tools."""

import json
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.trace import SpanKind, Status, StatusCode

NAME = "order-desk"
PROVIDER = "openai"  # as the conventions write it
MODEL = "mini-4"
MOST = 6

tracer = trace.get_tracer(__name__)

ORDERS = {"1001": {"customer": "Ann Lee", "status": "sent"}, "1002": {"customer": "Bo Ray", "status": "open"}}


def find_order(number):
    return ORDERS[number]


def find_parcel(number):
    raise TimeoutError(f"the carrier does not answer for the parcel of {ORDERS[number]['customer']}")


TOOLS = {"find_order": find_order, "find_parcel": find_parcel}


@contextmanager
def span(operation, what, kind=SpanKind.INTERNAL, **attributes):
    """A span by the conventions. Of an error only its class is kept, because its text may hold personal data."""
    values = {"gen_ai.operation.name": operation, **{f"gen_ai.{name.replace('__', '.')}": value for name, value in attributes.items()}}
    with tracer.start_as_current_span(f"{operation} {what}", kind=kind, attributes=values, record_exception=False, set_status_on_exception=False) as current:
        try:
            yield current
        except Exception as error:
            current.set_status(Status(StatusCode.ERROR))
            current.set_attribute("error.type", type(error).__name__)
            raise


def call_tool(call):
    """The result of a tool as a text. An error is told to the model, which can try something else."""
    try:
        with span("execute_tool", call["name"], tool__name=call["name"], tool__call__id=call["id"]):
            return json.dumps(TOOLS[call["name"]](**call["arguments"]))
    except Exception as error:
        return f"error: {error}"


def ask(model, messages):
    with span("chat", MODEL, SpanKind.CLIENT, provider__name=PROVIDER, request__model=MODEL) as current:
        reply = model(MODEL, messages)
        current.set_attributes({"gen_ai.response.model": reply["model"], "gen_ai.response.finish_reasons": [reply["stop"]],
                                "gen_ai.usage.input_tokens": reply["tokens_in"], "gen_ai.usage.output_tokens": reply["tokens_out"]})
    return reply


def answer(question, model, conversation):
    """``model(name, messages)`` gives {"model", "text", "calls": [{"id", "name", "arguments"}], "stop", "tokens_in", "tokens_out"}."""
    with span("invoke_agent", NAME, agent__name=NAME, conversation__id=conversation):
        return run(question, model)


def run(question, model):
    messages = [{"role": "user", "content": question}]
    for _ in range(MOST):
        reply = ask(model, messages)
        messages.append({"role": "assistant", "content": reply["text"], "calls": reply["calls"]})
        if not reply["calls"]:
            return reply["text"]
        for call in reply["calls"]:
            messages.append({"role": "tool", "id": call["id"], "content": call_tool(call)})
    raise RuntimeError(f"no answer to {question!r} after {MOST} calls of the model")
