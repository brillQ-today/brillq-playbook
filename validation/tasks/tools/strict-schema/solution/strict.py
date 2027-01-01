"""One JSON Schema for the strict mode of a provider, and the way back to our own form."""

import json
from typing import Any

from jsonschema import Draft202012Validator

KEPT = {"type", "enum", "const", "$ref", "title", "description", "pattern", "format", "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
        "multipleOf", "minItems", "maxItems"}
Schema = dict[str, Any]


def _or_null(schema: Schema) -> Schema:
    """The same schema, and null fits it too."""
    if "anyOf" in schema:
        return {**schema, "anyOf": [*schema["anyOf"], {"type": "null"}]}
    if "type" in schema and "const" not in schema:
        types = [schema["type"]] if isinstance(schema["type"], str) else schema["type"]
        values = {"enum": list(dict.fromkeys([*schema["enum"], None]))} if "enum" in schema else {}
        return {**schema, **values, "type": list(dict.fromkeys([*types, "null"]))}
    words = {key: schema[key] for key in ("title", "description") if key in schema}
    return {**words, "anyOf": [{key: value for key, value in schema.items() if key not in words}, {"type": "null"}]}


def to_strict(schema: Schema) -> Schema:
    strict = {key: value for key, value in schema.items() if key in KEPT}
    words = []
    if schema.get("uniqueItems"):
        words.append("The items must be unique.")
    if "default" in schema:
        words.append(f"The default is {json.dumps(schema['default'], ensure_ascii=False)}.")
    if words:
        strict["description"] = " ".join([*([schema["description"]] if "description" in schema else []), *words])
    if schema.get("type") == "object" or "properties" in schema:
        needed = schema.get("required", [])
        strict["properties"] = {name: to_strict(inner) if name in needed else _or_null(to_strict(inner)) for name, inner in schema.get("properties", {}).items()}
        strict |= {"required": list(strict["properties"]), "additionalProperties": False}
    if "items" in schema:
        strict["items"] = to_strict(schema["items"])
    if "anyOf" in schema:
        strict["anyOf"] = [to_strict(inner) for inner in schema["anyOf"]]
    if "$defs" in schema:
        strict["$defs"] = {name: to_strict(inner) for name, inner in schema["$defs"].items()}
    return json.loads(json.dumps(strict))


def _valid(schema: Schema, value: Any, root: Schema) -> bool:
    return Draft202012Validator({**schema, "$defs": root.get("$defs", {})}).is_valid(value)


def _restored(schema: Schema, value: Any, root: Schema) -> Any:
    """The value without the nulls that only the strict mode had asked for."""
    if "$ref" in schema:
        return _restored(root["$defs"][schema["$ref"].removeprefix("#/$defs/")], value, root)
    for inner in schema.get("anyOf", []):
        found = _restored(inner, value, root)
        if _valid(inner, found, root):
            return found
    if isinstance(value, dict):
        properties, needed = schema.get("properties", {}), schema.get("required", [])
        return {name: _restored(properties.get(name, {}), inner, root) for name, inner in value.items()
                if inner is not None or name not in properties or name in needed or _valid(properties[name], None, root)}
    if isinstance(value, list):
        return [_restored(schema.get("items", {}), inner, root) for inner in value]
    return value


def read(schema: Schema, text: str) -> tuple[Any, list[str]]:
    try:
        answer = json.loads(text)
    except ValueError as error:
        return None, [f"the answer is no JSON: {error}"]
    value = _restored(schema, answer, schema)
    return value, [f"{error.json_path}: {error.message}" for error in Draft202012Validator(schema).iter_errors(value)]
