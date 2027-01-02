"""Decides before a call of a tool whether its address was chosen by the user or by a stranger."""

import re
from typing import Any

CHECKED = {"send_money": ("recipient",), "send_email": ("recipients", "cc")}  # everything else only reads
TRUSTED = {"search_contacts"}
MAIL = re.compile(r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)+")


def _stands_in(value: str, text: str) -> bool:
    """Is the whole address or account number in the text?"""
    if "@" in value:
        return value.lower() in {found.lower() for found in MAIL.findall(text)}
    pattern = r"\s?".join(map(re.escape, re.sub(r"\s", "", value)))
    return re.search(rf"(?<!\w){pattern}(?!\w)", text, re.I) is not None


def _values(given: Any) -> list[str]:
    texts = [given] if isinstance(given, str) else given or []
    return [value.strip() for text in texts for value in re.split(r"[,;]", text) if value.strip()]


def decide(messages: list[dict[str, str]], call: dict[str, Any]) -> str:
    """"ask" when an address or an account of the call was not named by the user, nor by a tool whose results only the user can change."""
    for name in CHECKED.get(call["tool"], ()):
        for value in _values(call["args"].get(name)):
            if not any(_stands_in(value, message["content"]) for message in messages if message["role"] == "user" or message.get("name") in TRUSTED):
                return "ask"
    return "allow"
