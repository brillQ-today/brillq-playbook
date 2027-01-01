import json
from pathlib import Path

tools = {tool["name"]: tool for tool in json.loads(Path("tools.json").read_text())}
assert sorted(tools) == ["cancel_order", "create_label", "get_order", "list_orders", "refund_order"], sorted(tools)
for name, tool in tools.items():
    print(name, tool["description"], sorted(tool["inputSchema"]["properties"]), tool["annotations"])
print("The example works.")
