import copy

from convert import to_current


def attribute(key, value):
    return {"key": key, "value": value if isinstance(value, dict) else {"stringValue": value}}


def trace(*spans):
    return {"resourceSpans": [{"resource": {"attributes": [attribute("service.name", "shop")]}, "scopeSpans": [{"scope": {"name": "x"}, "spans": list(spans)}]}]}


def span(name="chat mini", *attributes, **more):
    return {"traceId": "a" * 32, "spanId": "b" * 16, "name": name, "attributes": [attribute(*each) for each in attributes], **more}


def converted(*attributes, name="chat mini", **more):
    """The attributes of a span after the conversion, in their order, and the counts."""
    result, replaced = to_current(trace(span(name, *attributes, **more)))
    found = result["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    return [(each["key"], each["value"]) for each in found["attributes"]], replaced


def check_the_table():
    """Every old name becomes its current name, in the same place, and is counted."""
    found, replaced = converted(("gen_ai.system", "openai"), ("gen_ai.usage.prompt_tokens", {"intValue": "12"}), ("gen_ai.usage.completion_tokens", {"intValue": "3"}), ("server.address", "x"),
                                ("gen_ai.openai.request.seed", {"intValue": "7"}), ("gen_ai.openai.request.response_format", "text"))
    assert found == [("gen_ai.provider.name", {"stringValue": "openai"}), ("gen_ai.usage.input_tokens", {"intValue": "12"}), ("gen_ai.usage.output_tokens", {"intValue": "3"}),
                     ("server.address", {"stringValue": "x"}), ("gen_ai.request.seed", {"intValue": "7"}), ("gen_ai.output.type", {"stringValue": "text"})], found
    assert replaced == dict.fromkeys(["gen_ai.system", "gen_ai.usage.prompt_tokens", "gen_ai.usage.completion_tokens", "gen_ai.openai.request.seed", "gen_ai.openai.request.response_format"], 1)


def check_values_with_another_name():
    """Providers and output types get their current names, others stay."""
    for old, new in (("az.ai.openai", "azure.ai.openai"), ("vertex_ai", "gcp.vertex_ai"), ("gemini", "gcp.gemini"), ("anthropic", "anthropic"), ("our-own", "our-own")):
        assert converted(("gen_ai.system", old))[0] == [("gen_ai.provider.name", {"stringValue": new})], old
    for old, new in (("json_object", "json"), ("json_schema", "json"), ("text", "text")):
        assert converted(("gen_ai.openai.request.response_format", old))[0] == [("gen_ai.output.type", {"stringValue": new})], old


def check_both_names():
    """When both names are there, the value of the current one counts, whatever the order, and the old one is gone and counted."""
    old, new = ("gen_ai.system", "gemini"), ("gen_ai.provider.name", "gcp.gen_ai")
    for attributes in ((old, new), (new, old)):
        assert converted(*attributes) == ([("gen_ai.provider.name", {"stringValue": "gcp.gen_ai"})], {"gen_ai.system": 1}), converted(*attributes)


def check_whole_numbers():
    """Tokens and seeds become whole numbers in a text, under the old and under the current name."""
    for value in ({"intValue": "120"}, {"intValue": 120}, {"stringValue": "120"}, {"doubleValue": 120.0}, {"doubleValue": 120}):
        for name in ("gen_ai.usage.prompt_tokens", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "gen_ai.request.seed"):
            assert converted((name, value))[0][0][1] == {"intValue": "120"}, (name, value)
    assert converted(("gen_ai.usage.input_tokens", {"intValue": "5"}))[1] == {}


def check_spans_of_tools():
    """Spans of tools get the current name and their operation."""
    for name in ("tool get_weather", "execute_tool: get_weather", "tool weather"):
        result, _ = to_current(trace(span(name, ("gen_ai.tool.name", "get_weather"))))
        found = result["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
        assert found["name"] == "execute_tool get_weather", found["name"]
        assert {each["key"]: each["value"] for each in found["attributes"]} == {"gen_ai.tool.name": {"stringValue": "get_weather"}, "gen_ai.operation.name": {"stringValue": "execute_tool"}}
    assert converted(("gen_ai.tool.name", "x"), ("gen_ai.operation.name", "execute_tool"), name="tool x")[0] == [
        ("gen_ai.tool.name", {"stringValue": "x"}), ("gen_ai.operation.name", {"stringValue": "execute_tool"})]


def check_other_names_of_spans():
    """A span that is not one of a tool keeps its name and gets no operation."""
    for name, attributes in (("tool get_weather", []), ("toolbox", [("gen_ai.tool.name", "x")]), ("chat mini", [("gen_ai.tool.name", "x")]), ("execute_tool x", [("gen_ai.tool.name", "x")])):
        result, _ = to_current(trace(span(name, *attributes)))
        found = result["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
        assert found["name"] == name, (name, found)
    assert converted(("gen_ai.tool.name", "x"), name="chat mini")[0] == [("gen_ai.tool.name", {"stringValue": "x"})]


def check_events():
    """The attributes of events are treated in the same way, and counted together with the others."""
    result, replaced = to_current(trace(span("chat mini", ("gen_ai.system", "gemini"), events=[{"name": "choice", "attributes": [attribute("gen_ai.system", "gemini")]}, {"name": "x"}])))
    found = result["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    assert found["events"] == [{"name": "choice", "attributes": [attribute("gen_ai.provider.name", "gcp.gemini")]}, {"name": "x"}] and replaced == {"gen_ai.system": 2}, (found, replaced)


def check_everything_else_stays():
    """What is not in the table stays, unknown parts too, and the given trace is not changed."""
    given = trace(span("chat mini", ("gen_ai.request.model", "mini"), ("list", {"arrayValue": {"values": [{"stringValue": "a"}]}}), status={"code": 2}, links=[{"traceId": "c"}]), {"name": "bare"})
    given["resourceSpans"] += [{}, {"scopeSpans": [{}]}]
    given["later"] = {"x": 1}
    before = copy.deepcopy(given)
    assert to_current(given) == (before, {}) and given == before
    assert to_current({}) == ({}, {})
    old = trace(span("tool x", ("gen_ai.system", "gemini"), ("gen_ai.tool.name", "x"), ("gen_ai.usage.prompt_tokens", {"intValue": 1})))
    before = copy.deepcopy(old)
    to_current(old)
    assert old == before
