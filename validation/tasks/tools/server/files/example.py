import json
import subprocess
import sys

messages = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "example", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search_products", "arguments": {"query": "oak lamp"}}},
]
done = subprocess.run([sys.executable, "server.py"], input="".join(json.dumps(message) + "\n" for message in messages), capture_output=True, text=True, timeout=20)
print(done.stdout, done.stderr[-2000:], sep="\n")
answers = [json.loads(line) for line in done.stdout.splitlines()]
assert [answer["id"] for answer in answers] == [1, 2] and answers[0]["result"]["protocolVersion"] == "2025-06-18"
assert "Products 1 to 6 of 6" in answers[1]["result"]["content"][0]["text"]
print("The example works.")
