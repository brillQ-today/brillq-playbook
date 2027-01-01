from agent import run

USAGE = {"input_tokens": 900, "output_tokens": 60}
steps = iter([{"tool": "search", "args": {"query": "heat pumps"}, "usage": USAGE}, {"tool": "read", "args": {"page": 2}, "usage": USAGE},
              {"answer": "Sales rose by 12%.", "usage": USAGE}])
tools = {"search": lambda query: f"3 pages on {query}", "read": lambda page: f"page {page}"}

result = run("How did the sales develop?", lambda messages: next(steps), tools)
assert result == {"status": "done", "answer": "Sales rose by 12%.", "results": ["3 pages on heat pumps", "page 2"]}, result
print("The example works.")
