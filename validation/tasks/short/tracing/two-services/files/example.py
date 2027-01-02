import json
import subprocess
import sys
import time
from pathlib import Path

Path("spans.jsonl").unlink(missing_ok=True)
stock = subprocess.Popen([sys.executable, "stock.py"], stdout=subprocess.PIPE, text=True)
try:
    url = stock.stdout.readline().strip()
    done = subprocess.run([sys.executable, "shop.py", url, "lamp"], capture_output=True, text=True, timeout=20)
    print(done.stdout, done.stderr[-2000:])
    assert json.loads(done.stdout) == {"sku": "lamp", "reserved": True}
    time.sleep(0.3)
finally:
    stock.kill()
spans = {span["name"]: span for span in map(json.loads, Path("spans.jsonl").read_text().splitlines())}
print(spans)
assert spans["check stock"]["trace_id"] == spans["reserve"]["trace_id"] and spans["check stock"]["parent_id"] == spans["reserve"]["span_id"]
print("The example works.")
