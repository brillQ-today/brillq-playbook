"""Adds up what the calls of models in a trace cost, for each ticket."""

from collections import defaultdict
from typing import Any

MILLION = 1_000_000
Prices = dict[str, dict[str, float]]


def _attributes(span: dict[str, Any]) -> dict[str, Any]:
    return {each["key"]: next(iter(each["value"].values()), None) for each in span.get("attributes", [])}


def _cost(call: dict[str, Any], prices: Prices) -> float | None:
    """What a call cost, or None when its price or its tokens are not known."""
    price = prices.get(call.get("gen_ai.response.model") or call.get("gen_ai.request.model") or "")
    read, written = call.get("gen_ai.usage.input_tokens"), call.get("gen_ai.usage.output_tokens")
    if price is None or read is None or written is None:
        return None
    return (int(read) * price["input"] + int(written) * price["output"]) / MILLION


def per_ticket(trace: dict[str, Any], prices: Prices) -> dict[str, dict[str, Any]]:
    runs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for resource in trace.get("resourceSpans", []):
        for scope in resource.get("scopeSpans", []):
            for span in scope.get("spans", []):
                runs[span["traceId"]].append(_attributes(span))
    tickets: dict[str, dict[str, Any]] = {}
    for spans in runs.values():
        ticket = next((span["ticket.id"] for span in spans if "ticket.id" in span), "unknown")
        total = tickets.setdefault(ticket, {"cost": 0.0, "calls": 0, "unpriced": 0})
        for call in (span for span in spans if span.get("gen_ai.operation.name") == "chat"):
            cost = _cost(call, prices)
            total["calls"] += 1
            total["unpriced"] += cost is None
            total["cost"] += cost or 0.0
    return tickets
