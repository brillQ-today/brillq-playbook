from history import compact
from size import size

talk = [{"role": "system", "content": "You are a helpful agent."}, {"role": "user", "content": "Find the bug."}]
for i in range(6):
    call = {"id": f"c{i}", "type": "function", "function": {"name": "read_file", "arguments": f'{{"path": "part{i}.py"}}'}}
    talk += [{"role": "assistant", "content": None, "tool_calls": [call]}, {"role": "tool", "tool_call_id": f"c{i}", "content": "x = 1\n" * 200}]

result = compact(talk, 1500)
print(size(talk), "->", size(result))
assert size(result) <= 1500 and len(result) == len(talk)
assert result[3]["content"] == "[read_file: 1200 characters left out]", result[3]
print("The example works.")
