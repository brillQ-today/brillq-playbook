"""What calls of models cost, from the usage that OpenAI, Anthropic and Gemini report."""

from collections import defaultdict
from typing import Any

Prices = dict[str, dict[str, float]]


def _tokens(response: dict[str, Any]) -> dict[str, int]:
    """Every token once, by the kind that is paid."""
    if gemini := response.get("usageMetadata"):
        cached = gemini.get("cachedContentTokenCount") or 0
        return {"input": (gemini.get("promptTokenCount") or 0) - cached, "cached": cached, "written": 0,
                "output": (gemini.get("candidatesTokenCount") or 0) + (gemini.get("thoughtsTokenCount") or 0)}
    usage = response.get("usage")
    if not usage:
        raise ValueError("the response has no usage")
    sent = usage.get("input_tokens", usage.get("prompt_tokens")) or 0
    output = usage.get("output_tokens", usage.get("completion_tokens")) or 0
    details = usage.get("input_tokens_details") or usage.get("prompt_tokens_details") or {}
    inside = details.get("cached_tokens") or 0
    return {"input": sent - inside, "cached": inside + (usage.get("cache_read_input_tokens") or 0),
            "written": usage.get("cache_creation_input_tokens") or 0, "output": output}


def _name(response: dict[str, Any], prices: Prices) -> str:
    version = response.get("model") or response.get("modelVersion") or ""
    fitting = [name for name in prices if version.startswith(name)]
    if not fitting:
        raise LookupError(f"no price for the model {version!r}")
    return max(fitting, key=len)


def cost(response: dict[str, Any], prices: Prices) -> float:
    price = prices[_name(response, prices)]
    return sum(count * price.get(kind, price["input"]) for kind, count in _tokens(response).items()) / 1_000_000


def bill(responses: list[dict[str, Any]], prices: Prices) -> dict[str, Any]:
    models: dict[str, float] = defaultdict(float)
    for response in responses:
        models[_name(response, prices)] += cost(response, prices)
    return {"total": sum(models.values()), "models": dict(models)}
