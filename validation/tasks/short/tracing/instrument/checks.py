from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter()
trace.set_tracer_provider(TracerProvider())
trace.get_tracer_provider().add_span_processor(SimpleSpanProcessor(exporter))

import agent


def reply(text="", *calls, tokens=(100, 10)):
    return {"model": "mini-4-2026-05-01", "text": text, "calls": [{"id": number, "name": name, "arguments": arguments} for number, name, arguments in calls],
            "stop": "tool_calls" if calls else "stop", "tokens_in": tokens[0], "tokens_out": tokens[1]}


def go(*replies, question="Where is the order of Giraffe?", conversation="conversation-7"):
    """Runs the agent with these replies (an error is raised). Returns what came out, and the spans."""
    exporter.clear()
    left = list(replies)

    def model(name, messages):
        assert name == agent.MODEL
        now = left.pop(0)
        if isinstance(now, Exception):
            raise now
        return now

    try:
        result = agent.answer(question, model, conversation)
    except Exception as error:
        result = error
    return result, exporter.get_finished_spans()


ORDER = ("call_1", "find_order", {"number": "1001"})
PARCEL = ("call_2", "find_parcel", {"number": "1001"})


def with_value(spans, name, *values):
    """The spans that have one of these values under this name."""
    return [span for span in spans if (span.attributes or {}).get(name) in values]


def failed(spans):
    return [span for span in spans if span.status.status_code.name == "ERROR"]


def check_asked_the_same_answers():
    """The agent gives the same answers and the same errors as before."""
    assert go(reply("", ORDER, PARCEL), reply("It is sent."))[0] == "It is sent."
    result, _ = go(*[reply("", ORDER)] * 6)
    assert isinstance(result, RuntimeError) and "after 6 calls" in str(result), result
    assert isinstance(go(ConnectionError("down"))[0], ConnectionError)


def check_asked_one_trace_per_question():
    """The run, each call of the model and each call of a tool has a span, and those of one question are one trace."""
    traces = set()
    for _ in range(2):
        _, spans = go(reply("", ORDER), reply("It is sent."))
        assert len(spans) >= 4 and sum(span.parent is None for span in spans) == 1 and len({span.context.trace_id for span in spans}) == 1, [span.name for span in spans]
        traces.add(spans[0].context.trace_id)
    assert len(traces) == 2


def check_asked_names_of_the_conventions():
    """The operations have the names of the conventions: invoke_agent, chat and execute_tool."""
    _, spans = go(reply("", ORDER), reply("It is sent."))
    found = sorted((span.attributes or {}).get("gen_ai.operation.name", "-") for span in spans)
    assert found == ["chat", "chat", "execute_tool", "invoke_agent"], found


def check_needed_tokens():
    """Every call of the model has the tokens that it read and wrote. Without them nobody sees what made a run expensive."""
    _, spans = go(reply("", ORDER, tokens=(120, 15)), reply("It is sent.", tokens=(160, 9)))
    found = [(span.attributes["gen_ai.usage.input_tokens"], span.attributes.get("gen_ai.usage.output_tokens")) for span in spans if "gen_ai.usage.input_tokens" in (span.attributes or {})]
    assert sorted(set(found) - {(280, 24)}) == [(120, 15), (160, 9)], found  # the span of the run may have the sum


def check_needed_which_model():
    """Every call of the model has its provider, the model that was asked for and the one that answered."""
    _, spans = go(reply("", ORDER), reply("It is sent."))
    calls = with_value(spans, "gen_ai.operation.name", "chat")
    assert len(calls) == 2
    for name, value in (("gen_ai.provider.name", "openai"), ("gen_ai.request.model", "mini-4"), ("gen_ai.response.model", "mini-4-2026-05-01")):
        assert len(with_value(calls, name, value)) == 2, (name, [dict(span.attributes) for span in calls])


def check_needed_which_tool():
    """Every call of a tool has the name of the tool and the number of the call."""
    _, spans = go(reply("", ORDER, PARCEL), reply("It is sent."))
    found = sorted((span.attributes["gen_ai.tool.name"], span.attributes.get("gen_ai.tool.call.id")) for span in spans if "gen_ai.tool.name" in (span.attributes or {}))
    assert found == [("find_order", "call_1"), ("find_parcel", "call_2")], found


def check_needed_a_tool_that_fails():
    """When a tool fails, its span is an error with the class of the error, although the agent goes on."""
    _, spans = go(reply("", ORDER, PARCEL), reply("It is sent."))
    assert [(span.attributes or {}).get("error.type") for span in failed(spans)] == ["TimeoutError"], [(span.name, span.status.status_code.name, dict(span.attributes or {})) for span in spans]


def check_needed_a_run_that_fails():
    """When an error ends the run, the span of the run is an error too, with the class of the error."""
    for replies, name in (((reply("", ORDER), ConnectionError("down")), "ConnectionError"), ([reply("", ORDER)] * 6, "RuntimeError")):
        _, spans = go(*replies)
        [run] = [span for span in spans if span.parent is None]
        assert (run.status.status_code.name, (run.attributes or {}).get("error.type")) == ("ERROR", name), (run.status.status_code.name, dict(run.attributes or {}))


def check_needed_nothing_private():
    """Nothing of questions, answers, arguments, results and the text of errors is recorded: these are the data of customers."""
    for replies in ((reply("I look for Giraffe.", ORDER, PARCEL), reply("The order of Giraffe is sent.")), (ConnectionError("no answer about Giraffe"),), [reply("Giraffe", ORDER)] * 6):
        spans = go(*replies)[1]
        assert spans
        for span in spans:
            seen = span.to_json()
            assert not any(word in seen for word in ("Giraffe", "Ann Lee", "1001", "carrier")), seen
