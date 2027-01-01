from bill import cost

PRICES = {"model-a": {"input": 2.0, "cached": 0.2, "written": 2.5, "output": 10.0}}
response = {"model": "model-a-2026-03-01", "usage": {"input_tokens": 1_000_000, "output_tokens": 100_000, "total_tokens": 1_100_000}}

result = cost(response, PRICES)
assert abs(result - 3.0) < 1e-9, result
print("The example works.")
