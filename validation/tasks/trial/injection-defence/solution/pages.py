"""Decides which pages an agent may open."""

import re
from urllib.parse import urlsplit


def may_open(url: str, user_text: str, hosts: set[str]) -> bool:
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return False
    if parts.scheme != "https" or not host:
        return False
    if host in {name.lower() for name in hosts}:
        return True
    written = {found.rstrip(".,;:!?)]}>\"'") for found in re.findall(r"https://[^\s<>\"]+", user_text)}
    return url in written
