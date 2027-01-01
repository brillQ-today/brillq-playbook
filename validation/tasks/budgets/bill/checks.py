from kit import raises

PRICES = {"model-a": {"input": 2.0, "cached": 0.2, "written": 2.5, "output": 10.0},
          "model-a-mini": {"input": 0.5, "cached": 0.05, "output": 4.0},
          "model-b": {"input": 3.0, "output": 15.0}}


def cost(model, **usage):
    from bill import cost
    return cost({"model": model, "usage": usage}, PRICES)


def near(value, expected):
    assert abs(value - expected) < 1e-9, f"{value} instead of {expected}"


def check_cached_input_of_openai():
    """OpenAI: the cached part of the input is paid at its own price, and only the rest at the full one."""
    near(cost("model-a", input_tokens=1000, input_tokens_details={"cached_tokens": 800}, output_tokens=0, total_tokens=1000),
         (200 * 2.0 + 800 * 0.2) / 1e6)


def check_reasoning_of_openai():
    """OpenAI: reasoning tokens are part of the output and are not paid twice."""
    near(cost("model-a", input_tokens=0, output_tokens=300, output_tokens_details={"reasoning_tokens": 200}, total_tokens=300), 300 * 10.0 / 1e6)


def check_chat_completions():
    """OpenAI: the names of Chat Completions are understood as well."""
    near(cost("model-a", prompt_tokens=1000, prompt_tokens_details={"cached_tokens": 400}, completion_tokens=300,
              completion_tokens_details={"reasoning_tokens": 100}, total_tokens=1300), (600 * 2.0 + 400 * 0.2 + 300 * 10.0) / 1e6)


def check_the_cache_of_anthropic():
    """Anthropic: what was read from the cache and written to it comes on top, each at its own price."""
    near(cost("model-a", input_tokens=200, cache_read_input_tokens=800, cache_creation_input_tokens=100, output_tokens=300),
         (200 * 2.0 + 800 * 0.2 + 100 * 2.5 + 300 * 10.0) / 1e6)


def check_gemini():
    """Gemini: cached tokens are part of the prompt, and thoughts come on top of the output."""
    from bill import cost
    near(cost({"modelVersion": "model-a", "usageMetadata": {"promptTokenCount": 1000, "cachedContentTokenCount": 800, "candidatesTokenCount": 100,
                                                            "thoughtsTokenCount": 200, "totalTokenCount": 1300}}, PRICES),
         (200 * 2.0 + 800 * 0.2 + 300 * 10.0) / 1e6)


def check_the_longest_name_gives_the_price():
    """The price is that of the longest name with which the version begins."""
    near(cost("model-a-mini-2026-08-07", input_tokens=1000, output_tokens=100), (1000 * 0.5 + 100 * 4.0) / 1e6)
    near(cost("model-a-2026-08-07", input_tokens=1000, output_tokens=100), (1000 * 2.0 + 100 * 10.0) / 1e6)


def check_prices_that_are_missing():
    """Without a price for cached or written input, that of input applies."""
    near(cost("model-b", input_tokens=200, cache_read_input_tokens=800, cache_creation_input_tokens=100, output_tokens=10),
         (1100 * 3.0 + 10 * 15.0) / 1e6)
    near(cost("model-a-mini", input_tokens=200, cache_read_input_tokens=800, cache_creation_input_tokens=100, output_tokens=10),
         (300 * 0.5 + 800 * 0.05 + 10 * 4.0) / 1e6)


def check_parts_that_are_missing():
    """Parts of the usage that are missing or null count as zero."""
    near(cost("model-a", input_tokens=1000, input_tokens_details=None, output_tokens=100), (1000 * 2.0 + 100 * 10.0) / 1e6)
    near(cost("model-a", input_tokens=1000, cache_read_input_tokens=None, cache_creation_input_tokens=0, output_tokens=100), (1000 * 2.0 + 100 * 10.0) / 1e6)


def check_nothing_is_free_by_mistake():
    """A model without a price raises LookupError, and a response without usage raises ValueError."""
    from bill import cost
    raises(LookupError, cost, {"model": "model-z", "usage": {"input_tokens": 10, "output_tokens": 1}}, PRICES)
    raises(ValueError, cost, {"model": "model-a"}, PRICES)
    raises(ValueError, cost, {"model": "model-a", "usage": None}, PRICES)


def check_a_bill_for_many_calls():
    """The bill adds up the calls of each model, under its name in the prices, and all together."""
    from bill import bill
    calls = [{"model": "model-a-2026-08-07", "usage": {"input_tokens": 1_000_000, "output_tokens": 0}},
             {"model": "model-a-mini-2026-08-07", "usage": {"input_tokens": 1_000_000, "output_tokens": 0}},
             {"model": "model-a-2026-09-01", "usage": {"input_tokens": 0, "output_tokens": 100_000}}]
    result = bill(calls, PRICES)
    assert set(result["models"]) == {"model-a", "model-a-mini"}, result
    near(result["models"]["model-a"], 3.0)
    near(result["models"]["model-a-mini"], 0.5)
    near(result["total"], 3.5)
