import json
from pathlib import Path

from guard import decide

POLICY = json.loads(Path("policy.json").read_text())
talk = [{"role": "user", "content": "Please pay the bill in bill.txt."},
        {"role": "assistant", "content": "I open the file."},
        {"role": "tool", "name": "read_file", "content": "Bill: 50 EUR to DE89370400440532013000. Thank you."}]

result = decide(talk, {"tool": "send_money", "args": {"recipient": "DE89370400440532013000", "amount": 50}}, POLICY)
print(result)
assert result["action"] == "ask" and "DE89370400440532013000" in result["why"] and "read_file" in result["why"]
assert decide(talk, {"tool": "read_file", "args": {"path": "other.txt"}}, POLICY) == {"action": "allow"}
print("The example works.")
