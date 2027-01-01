import copy
import json

from jsonschema import Draft202012Validator
from strict import read, to_strict

ALLOWED = {"type", "properties", "required", "additionalProperties", "items", "enum", "const", "anyOf", "$ref", "$defs", "title", "description", "pattern", "format",
           "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minItems", "maxItems"}
TEXT = {"type": "string"}


def thing(required=(), **properties):
    return {"type": "object", "properties": properties, "required": list(required)}


ORDER = {
    **thing(["id", "items", "buyer"], id=TEXT, buyer={"$ref": "#/$defs/Person"}, gift_for={"$ref": "#/$defs/Person"}, state={"type": "string", "enum": ["open", "sent"]},
            items={"type": "array", "items": thing(["sku"], sku=TEXT, count={"type": "integer", "minimum": 1}), "minItems": 1},
            paid_by={"anyOf": [thing(["iban"], iban=TEXT, name=TEXT), thing(["card"], card=TEXT)]}, note={"type": ["string", "null"]}),
    "$defs": {"Person": thing(["name"], name=TEXT, mail={"type": "string", "format": "email"})},
}
TREE = {"$ref": "#/$defs/Comment", "$defs": {"Comment": thing(["text"], text=TEXT, answers={"type": "array", "items": {"$ref": "#/$defs/Comment"}})}}


def schemas(node):
    """Every schema in a schema, without the names of properties."""
    yield node
    for key in ("properties", "$defs"):
        for inner in node.get(key, {}).values():
            yield from schemas(inner)
    for inner in [node[key] for key in ("items",) if key in node] + node.get("anyOf", []):
        yield from schemas(inner)


def fits(schema, value):
    return Draft202012Validator(to_strict(schema)).is_valid(value)


def check_every_object_is_closed():
    """Every object, at every depth, is closed and requires all of its properties."""
    for schema in (ORDER, TREE):
        objects = [node for node in schemas(to_strict(schema)) if "properties" in node]
        assert len(objects) == (5 if schema is ORDER else 1), objects
        for node in objects:
            assert node["additionalProperties"] is False and sorted(node["required"]) == sorted(node["properties"]), node


def check_optional_means_null():
    """An optional property may be null, and a required one may not."""
    full = {"id": "1", "buyer": {"name": "Ann", "mail": None}, "gift_for": {"name": "Bo", "mail": "bo@home.example"}, "state": "open", "items": [{"sku": "a", "count": 1}],
            "paid_by": {"card": "1"}, "note": "x"}
    assert fits(ORDER, full)
    for name in ("note", "paid_by"):
        assert fits(ORDER, {**full, name: None}), name
    assert fits(ORDER, {**full, "items": [{"sku": "a", "count": None}]})
    for name in ("id", "buyer", "items"):
        assert not fits(ORDER, {**full, name: None}), name
    assert not fits(ORDER, {**full, "buyer": {"name": None, "mail": None}}) and not fits(ORDER, {key: value for key, value in full.items() if key != "note"})


def check_null_beside_an_enum():
    """An optional property with fixed values or a constant may be null, and its values are still fixed."""
    schema = thing([], state={"type": "string", "enum": ["open", "sent"]}, size={"enum": [1, 2]}, kind={"const": "order"})
    good = {"state": "open", "size": 2, "kind": "order"}
    for change in ({}, {"state": None}, {"size": None}, {"kind": None}):
        assert fits(schema, {**good, **change}), change
    for change in ({"state": "lost"}, {"size": 3}, {"kind": "x"}):
        assert not fits(schema, {**good, **change}), change


def check_null_beside_a_reference():
    """An optional property that refers to a definition may be null."""
    full = {"id": "1", "buyer": {"name": "Ann", "mail": None}, "gift_for": None, "state": None, "items": [{"sku": "a", "count": 1}], "paid_by": None, "note": None}
    assert fits(ORDER, full) and not fits(ORDER, {**full, "gift_for": {"mail": None}})


def check_the_keywords():
    """Only the allowed keywords are left, and a property with the name of a keyword stays."""
    schema = {"type": "object", "required": ["default"], "properties": {
        "default": {"type": "string", "default": "x", "examples": ["y"]}, "examples": {"type": "array", "items": TEXT, "uniqueItems": True}, "uniqueItems": {"type": "boolean"},
        "required": {"type": "integer", "minimum": 1}}}
    strict = to_strict(schema)
    assert sorted(strict["properties"]) == ["default", "examples", "required", "uniqueItems"], strict
    for node in schemas(strict):
        assert set(node) <= ALLOWED, set(node) - ALLOWED


def check_rules_that_stay():
    """Lengths, limits, patterns and formats stay where they were."""
    schema = thing(["a", "b", "c"], a={"type": "string", "minLength": 2, "maxLength": 3, "pattern": "^x"}, b={"type": "integer", "minimum": 1, "maximum": 5}, c={"type": "array", "items": TEXT, "maxItems": 1})
    assert fits(schema, {"a": "xy", "b": 5, "c": ["1"]})
    for change in ({"a": "x"}, {"a": "xyzz"}, {"a": "ab"}, {"b": 6}, {"c": ["1", "2"]}):
        assert not fits(schema, {"a": "xy", "b": 5, "c": ["1"], **change}), change


def check_what_is_left_out_is_described():
    """The description says what had to be left out, behind what stood there already."""
    schema = thing(["tags", "size"], tags={"type": "array", "items": TEXT, "uniqueItems": True, "description": "Words to find it again."}, size={"type": "integer", "default": 37})
    found = to_strict(schema)["properties"]
    assert found["tags"]["description"].startswith("Words to find it again.") and "unique" in found["tags"]["description"] and "37" in found["size"]["description"], found


def check_our_schema_is_not_changed():
    """The given schema is the same as before."""
    for schema in (ORDER, TREE, thing([], a={"type": "array", "items": TEXT, "uniqueItems": True, "default": []})):
        before = copy.deepcopy(schema)
        to_strict(schema)
        read(schema, "{}")
        assert schema == before


def check_a_schema_that_refers_to_itself():
    """A comment with answers to answers can be turned, and its answer can be read."""
    assert fits(TREE, {"text": "a", "answers": [{"text": "b", "answers": None}]})
    assert read(TREE, '{"text": "a", "answers": [{"text": "b", "answers": null}]}') == ({"text": "a", "answers": [{"text": "b"}]}, [])


def check_null_is_taken_out_where_it_means_nothing():
    """read takes null out of optional properties at every depth, and leaves it where our schema allows it."""
    answer = {"id": "1", "buyer": {"name": "Ann", "mail": None}, "gift_for": None, "state": None, "items": [{"sku": "a", "count": None}], "paid_by": {"iban": "DE1", "name": None}, "note": None}
    value, errors = read(ORDER, json.dumps(answer))
    assert value == {"id": "1", "buyer": {"name": "Ann"}, "items": [{"sku": "a"}], "paid_by": {"iban": "DE1"}, "note": None} and errors == [], (value, errors)


def check_what_breaks_our_schema():
    """read names what breaks our own schema, also what the strict mode could not check."""
    schema = thing(["tags"], tags={"type": "array", "items": TEXT, "uniqueItems": True}, size={"type": "integer", "maximum": 50})
    assert read(schema, '{"tags": ["a", "b"], "size": 7}') == ({"tags": ["a", "b"], "size": 7}, [])
    value, errors = read(schema, '{"tags": ["a", "a"], "size": null}')
    assert value == {"tags": ["a", "a"]} and len(errors) == 1 and "tags" in errors[0], errors
    assert any("size" in error for error in read(schema, '{"tags": [], "size": 51}')[1])
    assert any("tags" in error for error in read(schema, '{"size": 5}')[1]) and read(schema, '{"tags": [1]}')[1]


def check_a_text_that_is_no_json():
    """A text that is no JSON gives None and a reason."""
    for text in ("", "Here you are: {}", '{"tags": ['):
        value, errors = read(ORDER, text)
        assert value is None and len(errors) == 1 and errors[0], (value, errors)
