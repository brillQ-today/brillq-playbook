import sys
from pathlib import Path

from runner import evaluate

AGENT = "import sys; text = open('name.txt').read(); open('name.txt', 'w').write(text.upper() if 'capital' in sys.stdin.read() else text)"
TASK = {"name": "capitals", "prompt": "Write the name in capital letters.", "files": {"name.txt": "ada"},
        "check": lambda folder: Path(folder, "name.txt").read_text() == "ADA"}

result = evaluate([sys.executable, "-c", AGENT], [TASK], k=2)
print(result)
assert result == {"capitals": [True, True]}
print("The example works.")
