We ask a model for answers in JSON. The provider makes sure that the answer fits our schema, but only in its strict mode, and the strict mode takes only a part of JSON Schema. Please write `strict.py` with two functions.

`to_strict(schema: dict) -> dict` turns our schema into one for the strict mode:

- Every object has `additionalProperties: false`, and all of its properties are in `required`.
- So a property that we had left optional is allowed to be `null`. A property that was required is not, unless our schema allows it.
- Only these keywords may stand in the result: `type`, `properties`, `required`, `additionalProperties`, `items`, `enum`, `const`, `anyOf`, `$ref`, `$defs`, `title`, `description`, `pattern`, `format`, `minLength`, `maxLength`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf`, `minItems`, `maxItems`. Of course a property may be called `default` or `examples`. It stays.
- The model should still know what we had to leave out. `uniqueItems` and `default` are written into the `description` of the same place in words: with the word `unique`, or with the value of the default. A description that is there already stays in front.
- Our schema is not changed. It may refer to itself (`$ref`), as a comment with answers does.

`read(schema: dict, text: str) -> tuple[Any, list[str]]` takes our own schema and the text that the model has written for the strict one:

- It gives the answer in the form of our schema: an optional property that is `null` is taken out, unless our schema allows `null` there.
- The list says what in this answer breaks our schema, also what the strict mode could not check. Each text names the property. It is empty when all is well.
- When the text is no JSON, the result is `(None, ["..."])`.

Our schemas use the keywords above, and also `uniqueItems`, `default` and `examples`. References look like `#/$defs/Name`. The package `jsonschema` is installed. `example.py` shows a small case.
