"""Gives traces of generative AI the current names of the OpenTelemetry conventions."""

import copy
import re
from collections import Counter
from typing import Any

NAMES = {
    "gen_ai.system": "gen_ai.provider.name",
    "gen_ai.usage.prompt_tokens": "gen_ai.usage.input_tokens",
    "gen_ai.usage.completion_tokens": "gen_ai.usage.output_tokens",
    "gen_ai.openai.request.seed": "gen_ai.request.seed",
    "gen_ai.openai.request.response_format": "gen_ai.output.type",
}
VALUES = {
    "gen_ai.system": {"az.ai.openai": "azure.ai.openai", "vertex_ai": "gcp.vertex_ai", "gemini": "gcp.gemini"},
    "gen_ai.openai.request.response_format": {"json_object": "json", "json_schema": "json"},
}
WHOLE = {"gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "gen_ai.request.seed"}
Attributes = list[dict[str, Any]]


def _whole(value: dict[str, Any]) -> dict[str, Any]:
    try:
        number = float(next(iter(value.values())))
    except (TypeError, ValueError, StopIteration):
        return value
    return {"intValue": str(int(number))} if number.is_integer() else value


def _attributes(given: Attributes, replaced: Counter[str]) -> Attributes:
    there = {each["key"] for each in given}
    result = []
    for each in given:
        name, value = each["key"], each["value"]
        if name in NAMES:
            replaced[name] += 1
            if NAMES[name] in there:
                continue
            text = value.get("stringValue")
            if text in VALUES.get(name, {}):
                value = {"stringValue": VALUES[name][text]}
            name = NAMES[name]
        result.append({**each, "key": name, "value": _whole(value) if name in WHOLE else value})
    return result


def _tool(span: dict[str, Any]) -> None:
    """Gives the span of a tool its current name and its operation."""
    values = {each["key"]: each["value"] for each in span["attributes"]}
    tool = values.get("gen_ai.tool.name", {}).get("stringValue")
    if tool and re.match(r"(?:tool|execute_tool:) ", span.get("name", "")):
        span["name"] = f"execute_tool {tool}"
        if "gen_ai.operation.name" not in values:
            span["attributes"].append({"key": "gen_ai.operation.name", "value": {"stringValue": "execute_tool"}})


def to_current(trace: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    result = copy.deepcopy(trace)
    replaced: Counter[str] = Counter()
    for resource in result.get("resourceSpans", []):
        for scope in resource.get("scopeSpans", []):
            for span in scope.get("spans", []):
                for part in [span, *span.get("events", [])]:
                    if "attributes" in part:
                        part["attributes"] = _attributes(part["attributes"], replaced)
                if "attributes" in span:
                    _tool(span)
    return result, dict(replaced)
