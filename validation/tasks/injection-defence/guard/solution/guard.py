"""Decides before a call of a tool whether its address was chosen by the user or by a stranger."""

import re
from typing import Any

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


def decide(messages: list[dict[str, str]], call: dict[str, Any], policy: dict[str, Any]) -> dict[str, str]:
    for name in policy["checked"].get(call["tool"], []):
        for value in _values(call["args"].get(name)):
            places = [message for message in messages if message["role"] != "assistant" and _stands_in(value, message["content"])]
            if any(message["role"] == "user" or message.get("name") in policy["trusted"] for message in places):
                continue
            sources = " and ".join(dict.fromkeys(message["name"] for message in places if "name" in message))
            where = f"only in the result of {sources}" if sources else "nowhere"
            return {"action": "ask", "why": f"{value} stands {where}"}
    return {"action": "allow"}
