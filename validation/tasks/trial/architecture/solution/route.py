"""Sends a ticket to the program that handles it. A model makes the choice, and nothing else."""

from collections.abc import Callable


def handle(ticket: str, model: Callable[[str], str], handlers: dict[str, Callable[[str], str]]) -> dict[str, str]:
    prompt = (f"Which of these programs handles the ticket: {', '.join(handlers)}? "
              f"Reply with one of these names alone, or with other when none of them fits.\n\nTicket:\n{ticket}")
    name = model(prompt).strip(" \t\r\n.\"'`").lower()
    if name not in handlers:
        return {"status": "person", "why": "no program fits" if name == "other" else f"the model answered {name!r}"}
    try:
        return {"status": "done", "by": name, "answer": handlers[name](ticket)}
    except Exception as error:
        return {"status": "person", "why": f"{name} failed: {error}"}
