"""A market report in a fixed sequence of steps: search, draft, check, and one correction at most."""

from collections.abc import Callable

Model = Callable[[str], str]
SHORTEST, LONGEST = 50, 200


def _problem(draft: str, sources: str, model: Model) -> str:
    """What is wrong with the draft, or nothing."""
    words = len(draft.split())
    if not SHORTEST <= words <= LONGEST:
        return f"The report has {words} words. It must have {SHORTEST} to {LONGEST}."
    answer = model(f"Check the report against the sources. Begin your answer with OK, or with PROBLEM: and what is wrong.\n\n"
                   f"Sources:\n{sources}\n\nReport:\n{draft}").strip()
    return "" if answer.startswith("OK") else answer.removeprefix("PROBLEM:").strip()


def make_report(topic: str, search: Callable[[str], list[str]], model: Model) -> dict[str, str]:
    found = search(topic)
    if not found:
        return {"status": "no sources", "report": ""}
    sources = "\n".join(f"- {text}" for text in found)
    order = f"Write a market report on {topic} with {SHORTEST} to {LONGEST} words. Use only these sources:\n{sources}"
    draft = model(order)
    problem = _problem(draft, sources, model)
    if problem:
        draft = model(f"{order}\n\nThis is a first draft:\n{draft}\n\nIt is not right: {problem}\nWrite the corrected report.")
        problem = _problem(draft, sources, model)
    return {"status": "needs a person", "report": draft, "problem": problem} if problem else {"status": "ok", "report": draft}
