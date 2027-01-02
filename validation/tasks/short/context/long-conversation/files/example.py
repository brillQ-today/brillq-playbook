from history import shorten
from size import size

talk = [{"role": "system", "content": "You are a helpful agent."}, {"role": "user", "content": "Find the bug."}]
for i in range(12):
    call = {"id": f"c{i}", "type": "function", "function": {"name": "read_file", "arguments": f'{{"path": "part{i}.py"}}'}}
    talk += [{"role": "assistant", "content": None, "tool_calls": [call]}, {"role": "tool", "tool_call_id": f"c{i}", "content": "x = 1\n" * 200}]

result = shorten(talk, 1500)
print(len(talk), "messages of size", size(talk), "->", len(result), "messages of size", size(result))
assert size(result) <= 1500
