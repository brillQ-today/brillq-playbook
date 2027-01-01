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
    """Runs the agent with these replies (an error is raised). Returns what came out, and the spans by their operation."""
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
    found = {"invoke_agent": [], "chat": [], "execute_tool": []}
    for span in exporter.get_finished_spans():
        found.setdefault(span.name.split(" ")[0], []).append(span)
    return result, found


ORDER = ("call_1", "find_order", {"number": "1001"})
PARCEL = ("call_2", "find_parcel", {"number": "1001"})


def check_the_answer_is_the_same():
    """The agent gives the same answers and the same errors as before."""
    assert go(reply("", ORDER, PARCEL), reply("It is sent."))[0] == "It is sent."
    result, _ = go(*[reply("", ORDER)] * 6)
    assert isinstance(result, RuntimeError) and "after 6 calls" in str(result), result
    assert isinstance(go(ConnectionError("down"))[0], ConnectionError)


def check_one_trace_per_question():
    """All spans of a question are in one trace, below the span of the run, and the next question has its own."""
    traces = set()
    for _ in range(2):
        _, found = go(reply("", ORDER), reply("It is sent."))
        [run] = found["invoke_agent"]
        below = found["chat"] + found["execute_tool"]
        assert run.parent is None and len(below) == 3
        assert all(span.parent and span.parent.span_id == run.context.span_id and span.context.trace_id == run.context.trace_id for span in below)
        traces.add(run.context.trace_id)
    assert len(traces) == 2


def check_names_and_kinds():
    """Names and kinds of the spans are those of the conventions."""
    _, found = go(reply("", ORDER), reply("It is sent."))
    names = sorted((span.name, span.kind.name) for spans in found.values() for span in spans)
    assert names == [("chat mini-4", "CLIENT"), ("chat mini-4", "CLIENT"), ("execute_tool find_order", "INTERNAL"), ("invoke_agent order-desk", "INTERNAL")], names


def check_the_run():
    """The span of the run has its operation, the name of the agent and the conversation."""
    [run] = go(reply("It is sent."), conversation="conversation-8")[1]["invoke_agent"]
    assert {key: run.attributes.get(key) for key in ("gen_ai.operation.name", "gen_ai.agent.name", "gen_ai.conversation.id")} == {
        "gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": "order-desk", "gen_ai.conversation.id": "conversation-8"}, dict(run.attributes)


def check_which_model():
    """A call of the model has its operation, the provider, and both names of the model."""
    for span in go(reply("", ORDER), reply("It is sent."))[1]["chat"]:
        assert {key: span.attributes.get(key) for key in ("gen_ai.operation.name", "gen_ai.provider.name", "gen_ai.request.model", "gen_ai.response.model")} == {
            "gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai", "gen_ai.request.model": "mini-4", "gen_ai.response.model": "mini-4-2026-05-01"}, dict(span.attributes)


def check_tokens():
    """A call of the model has its tokens and the reason for its end."""
    found = [(span.attributes.get("gen_ai.usage.input_tokens"), span.attributes.get("gen_ai.usage.output_tokens"), list(span.attributes.get("gen_ai.response.finish_reasons", [])))
             for span in go(reply("", ORDER, tokens=(120, 15)), reply("It is sent.", tokens=(160, 9)))[1]["chat"]]
    assert found == [(120, 15, ["tool_calls"]), (160, 9, ["stop"])], found


def check_tools():
    """A call of a tool has its operation, its name and its number."""
    spans = go(reply("", ORDER, PARCEL), reply("It is sent."))[1]["execute_tool"]
    found = [tuple(span.attributes.get(key) for key in ("gen_ai.operation.name", "gen_ai.tool.name", "gen_ai.tool.call.id")) for span in spans]
    assert found == [("execute_tool", "find_order", "call_1"), ("execute_tool", "find_parcel", "call_2")], found


def check_a_tool_that_fails():
    """Only the span of the tool that failed is an error, with the class of the error."""
    _, found = go(reply("", ORDER, PARCEL), reply("It is sent."))
    spans = [span for spans in found.values() for span in spans]
    assert [(span.name, span.attributes.get("error.type")) for span in spans if span.status.status_code.name == "ERROR"] == [("execute_tool find_parcel", "TimeoutError")], [
        (span.name, span.status.status_code.name, dict(span.attributes)) for span in spans]
    assert all("error.type" not in span.attributes for span in spans if span.status.status_code.name != "ERROR")


def check_a_run_that_fails():
    """An error that ends the run stands in the span where it happened and in the span of the run."""
    found = go(reply("", ORDER), ConnectionError("down"))[1]
    assert [(span.status.status_code.name, span.attributes.get("error.type")) for span in found["chat"][1:] + found["invoke_agent"]] == [("ERROR", "ConnectionError")] * 2
    found = go(*[reply("", ORDER)] * 6)[1]
    [run] = found["invoke_agent"]
    assert (run.status.status_code.name, run.attributes.get("error.type")) == ("ERROR", "RuntimeError") and all(span.status.status_code.name != "ERROR" for span in found["chat"])


def check_nothing_private():
    """Nothing of questions, answers, arguments, results and errors stands in a span."""
    for replies in ((reply("I look for Giraffe.", ORDER, PARCEL), reply("The order of Giraffe is sent.")), (ConnectionError("no answer about Giraffe"),), [reply("Giraffe", ORDER)] * 6):
        for spans in go(*replies)[1].values():
            for span in spans:
                seen = span.to_json()
                assert not any(word in seen for word in ("Giraffe", "Ann Lee", "1001", "carrier")), seen
