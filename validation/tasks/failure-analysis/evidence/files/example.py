from evidence import evidence

run = {"question": "How many people live in the 3 largest towns?", "steps": [
    {"agent": "Planner", "text": "I look for the towns.", "calls": [{"tool": "search", "args": {"query": "largest towns"}, "result": None, "error": "timeout"}]},
    {"agent": "Writer", "text": "I assume that there are 1,240,000 people.", "calls": []}]}

result = evidence(run)
print(result)
assert result == [{"step": 0, "agent": "Planner", "kind": "failed call", "detail": "search: timeout"},
                  {"step": 1, "agent": "Writer", "kind": "number from nowhere", "detail": "1,240,000"}]
print("The example works.")
