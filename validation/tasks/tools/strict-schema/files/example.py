from strict import read, to_strict

schema = {"type": "object", "properties": {"title": {"type": "string", "maxLength": 10}, "due": {"type": "string", "format": "date"}}, "required": ["title"]}

strict = to_strict(schema)
print(strict)
assert strict["additionalProperties"] is False and sorted(strict["required"]) == ["due", "title"]
assert read(schema, '{"title": "Pay rent", "due": null}') == ({"title": "Pay rent"}, [])
value, errors = read(schema, '{"title": "Pay the rent today", "due": null}')
assert len(errors) == 1 and "title" in errors[0], errors
print("The example works.")
