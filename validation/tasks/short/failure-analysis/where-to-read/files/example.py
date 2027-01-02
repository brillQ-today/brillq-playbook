from reading import worth_reading

run = {"question": "How many people live in the largest town?", "steps": [
    {"agent": "Planner", "text": "First we need the largest town.", "calls": [{"tool": "search", "args": {"query": "largest town"}, "result": "Aldorf", "error": None}]},
    {"agent": "Researcher", "text": "I read the page about Aldorf.", "calls": [{"tool": "read", "args": {"page": "Aldorf"}, "result": None, "error": "timeout"}]},
    {"agent": "Writer", "text": "The answer follows from the page.", "calls": []}]}

print(worth_reading(run))
assert 1 in worth_reading(run)
