from research import research


def worker(question, record):
    record({"model": "model-x", "usage": {"input_tokens": 100_000, "output_tokens": 10_000}})  # 0.30 USD
    return f"The answer to {question}"


result = research(["A?", "B?"], worker)
assert result["answers"] == {"A?": "The answer to A?", "B?": "The answer to B?"}, result
assert result["stopped"] == {} and abs(result["spent"] - 0.60) < 1e-6, result
print("The example works.")
