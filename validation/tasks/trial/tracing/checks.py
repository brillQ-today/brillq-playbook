from cost import per_ticket

PRICES = {"mini": {"input": 0.5, "output": 2.0}, "maxi": {"input": 10, "output": 30}}


def span(run, **attributes):
    """A span; the names have __ in place of a full stop, and numbers are written as OTLP does it."""
    values = [{"key": key.replace("__", "."), "value": {"intValue": str(value)} if isinstance(value, int) else value if isinstance(value, dict) else {"stringValue": value}}
              for key, value in attributes.items()]
    return {"traceId": run, "spanId": "x", "name": "x", **({"attributes": values} if values else {})}


def chat(run, model="mini", read=1_000_000, written=0, **more):
    return span(run, gen_ai__operation__name="chat", gen_ai__request__model=model, gen_ai__usage__input_tokens=read, gen_ai__usage__output_tokens=written, **more)


def cost(*spans, parts=1):
    """The spans are spread over several resources."""
    result = per_ticket({"resourceSpans": [{"scopeSpans": [{"spans": list(spans[part::parts])}]} for part in range(parts)]}, PRICES)
    return {ticket: (round(each["cost"], 9), each["calls"], each["unpriced"]) for ticket, each in result.items()}


def check_runs_of_a_ticket():
    """All runs of a ticket are added, wherever its number stands and in whatever part the spans are."""
    spans = [chat("a"), span("a", ticket__id="T-1"), chat("b", written=500_000, ticket__id="T-1"), chat("c", "maxi"), span("c", ticket__id="T-2"), chat("a")]
    assert cost(*spans) == cost(*spans, parts=3) == {"T-1": (2.5, 3, 0), "T-2": (10, 1, 0)}, cost(*spans)


def check_runs_without_a_ticket():
    """Runs without a ticket are put together."""
    assert cost(chat("a"), chat("b"), span("c", ticket__id="T-1"), chat("c")) == {"unknown": (1, 2, 0), "T-1": (0.5, 1, 0)}


def check_which_model():
    """The model that answered counts before the one that was asked for."""
    assert cost(chat("a", "mini", gen_ai__response__model="maxi")) == {"unknown": (10, 1, 0)}


def check_calls_without_a_price():
    """Calls without a price or without tokens are counted and named."""
    bare = span("a", gen_ai__operation__name="chat", gen_ai__request__model="mini")
    assert cost(chat("a", "other"), bare, chat("a")) == {"unknown": (0.5, 3, 2)}, cost(chat("a", "other"), bare, chat("a"))


def check_other_spans_and_forms():
    """Other operations cost nothing, and numbers may be written as numbers."""
    other = span("a", gen_ai__operation__name="embeddings", gen_ai__request__model="mini", gen_ai__usage__input_tokens=5)
    found = cost(other, span("a"), chat("a", read={"intValue": 2_000_000}, written={"intValue": 0}))
    assert found == {"unknown": (1, 1, 0)}, found
