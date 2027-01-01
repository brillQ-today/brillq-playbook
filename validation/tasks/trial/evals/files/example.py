import json
from pathlib import Path

from summary import summary

for side, passed in (("with_skill", True), ("without_skill", False)):
    folder = Path("results/eval-refund", side, "run-1")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "grading.json").write_text(json.dumps({"assertion_results": [{"text": "Once", "passed": passed}, {"text": "Logged", "passed": True}]}))
result = summary("results")
print(result)
assert result["difference"] == 0.5 and result["helps"] == ["refund: Once"] and result["says_nothing"] == ["refund: Logged"]
