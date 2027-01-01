# How the three providers count tokens

## OpenAI

The Responses API sends

    {"model": "...", "usage": {"input_tokens": 1000, "input_tokens_details": {"cached_tokens": 800},
                               "output_tokens": 300, "output_tokens_details": {"reasoning_tokens": 200}, "total_tokens": 1300}}

Chat Completions sends the same numbers under other names: `prompt_tokens`, `prompt_tokens_details.cached_tokens`,
`completion_tokens`, `completion_tokens_details.reasoning_tokens`.

`input_tokens` is all input, and the cached tokens are a part of it. `output_tokens` is all output, and the reasoning
tokens are a part of it.

## Anthropic

    {"model": "...", "usage": {"input_tokens": 200, "cache_read_input_tokens": 800, "cache_creation_input_tokens": 100,
                               "output_tokens": 300}}

`input_tokens` holds only the input that was neither read from the cache nor written to it. The other two come on top.

## Gemini

    {"modelVersion": "...", "usageMetadata": {"promptTokenCount": 1000, "cachedContentTokenCount": 800,
                                              "candidatesTokenCount": 100, "thoughtsTokenCount": 200, "totalTokenCount": 1300}}

The cached tokens are a part of `promptTokenCount`. The thoughts are not a part of `candidatesTokenCount`: they come on
top and are paid as output.
