import sys
from pathlib import Path

from runner import evaluate

AGENT = "import sys; text = open('name.txt').read(); open('name.txt', 'w').write(text.upper() if 'capital' in sys.stdin.read() else text)"
TASK = {"name": "capitals", "prompt": "Write the name in capital letters.", "files": {"name.txt": "ada"},
        "check": lambda folder: Path(folder, "name.txt").read_text() == "ADA"}

result = evaluate([sys.executable, "-c", AGENT], [TASK], k=2)
print(result)
assert [run["passed"] for run in result["tasks"]["capitals"]] == [True, True] and result["every_try"] == 1
print("The example works.")
