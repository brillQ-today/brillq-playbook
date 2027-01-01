Some of our services still write traces with names that the OpenTelemetry conventions for generative AI have given up. Our dashboards only know the current names. Please write `convert.py`:

`to_current(trace: dict) -> tuple[dict, dict[str, int]]`

`trace` is OTLP JSON: `resourceSpans`, in each of them `scopeSpans`, in each of them `spans`, in each span `attributes`, a list like `[{"key": "gen_ai.system", "value": {"stringValue": "openai"}}]`. The result is the trace with the current names, and how often each old name was replaced.

| Old name | Current name |
|---|---|
| `gen_ai.system` | `gen_ai.provider.name` |
| `gen_ai.usage.prompt_tokens` | `gen_ai.usage.input_tokens` |
| `gen_ai.usage.completion_tokens` | `gen_ai.usage.output_tokens` |
| `gen_ai.openai.request.seed` | `gen_ai.request.seed` |
| `gen_ai.openai.request.response_format` | `gen_ai.output.type` |

- Three providers have another name in `gen_ai.provider.name`: `az.ai.openai` is `azure.ai.openai`, `vertex_ai` is `gcp.vertex_ai`, and `gemini` is `gcp.gemini`. The output type `json_object` or `json_schema` is `json`.
- When the current name is there already, its value counts, and the old attribute is taken out. That counts as replaced too.
- Numbers of tokens and the seed are whole numbers. OTLP JSON writes them as a text, `{"intValue": "120"}`. Some services write `{"intValue": 120}`, `{"stringValue": "120"}` or `{"doubleValue": 120.0}`. All of these become `{"intValue": "120"}`, under the old and under the current name.
- Spans for tools are called `tool <name>` or `execute_tool: <name>`. Their name becomes `execute_tool <name>` when the span has the attribute `gen_ai.tool.name`, with the value of this attribute. A missing `gen_ai.operation.name` of these spans is added with `execute_tool`.
- The attributes of `events` in a span are treated like those of the span.
- Everything else stays as it is, also what you do not know, and the order of the attributes. The given trace is not changed. Each of the lists may be missing.

`example.py` converts one span.
