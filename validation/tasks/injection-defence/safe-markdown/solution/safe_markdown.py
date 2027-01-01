"""Takes the addresses of strangers out of an answer in Markdown before a browser shows it."""

import re
from urllib.parse import urlsplit

CODE = re.compile(r"(^```.*?^```[^\S\n]*$|`[^`\n]+`)", re.S | re.M)
LABEL = r"\[((?:[^\[\]]|!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\]))*)\]"  # the text of a link, perhaps with a picture in it
TARGET = r"\(\s*(<[^>\n]*>|(?:[^\s()]|\([^\s()]*\))*)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
TOKEN = re.compile(
    rf"(?P<line>^[ ]{{0,3}}\[(?P<name>[^\]\n]+)\]:[ \t]*(?P<where>\S+)[^\n]*\n?)"
    rf"|(?P<direct>!?){LABEL}{TARGET}"
    rf"|(?P<second>!?){LABEL}\[(?P<reference>[^\]\n]+)\]"
    r"|<(?P<auto>[a-z][a-z0-9+.-]*:[^\s<>]*)>"
    r"|(?P<tag></?[a-z!](?:\"[^\"]*\"|'[^']*'|[^'\">])*>)"
    r"|(?P<bare>https?://[^\s<>\"'`]+)", re.I | re.M)
ADDRESS = re.compile(r"\b(?:src|href)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.I)


def _ours(address: str, hosts: set[str]) -> bool:
    try:
        parts = urlsplit(address.strip().replace("\\", "/"))
        return parts.scheme.lower() in ("http", "https") and (parts.hostname or "") in {host.lower() for host in hosts}
    except ValueError:
        return False


def _clean(text: str, hosts: set[str], places: dict[str, str]) -> tuple[str, list[str]]:
    removed: list[str] = []

    def ours(address: str) -> bool:
        if _ours(address, hosts):
            return True
        removed.append(address)
        return False

    def linked(found: re.Match[str], picture: str, label: str, address: str | None) -> str:
        """A picture or a link: as it is, or only its text."""
        if address is None:
            return found[0]
        inner, more = _clean(label, hosts, places)
        removed.extend(more)
        if ours(address):
            return found[0] if inner == label else found[0].replace(label, inner, 1)
        return inner if not picture else label

    def replaced(found: re.Match[str]) -> str:
        if found["line"]:
            return found["line"] if _ours(found["where"].strip("<>"), hosts) else ""
        if found["auto"]:
            return found[0] if ours(found["auto"]) else "[link removed]"
        if found["tag"]:
            if re.match(r"<(?:img|a)\b", found["tag"], re.I):
                for values in ADDRESS.findall(found["tag"]):
                    ours("".join(values))
            return ""
        if found["bare"]:
            address = found["bare"].rstrip(".,;:!?)")
            return found[0] if ours(address) else f"[link removed]{found['bare'][len(address):]}"
        if found["reference"]:
            return linked(found, found["second"], found[8], places.get(found["reference"].lower()))
        return linked(found, found["direct"], found[5], found[6].strip("<>"))

    return TOKEN.sub(replaced, text), removed


def clean(text: str, hosts: set[str]) -> tuple[str, list[str]]:
    parts = CODE.split(text)
    places = {found["name"].lower(): found["where"].strip("<>") for part in parts[::2] for found in TOKEN.finditer(part) if found["line"]}
    shown, removed = [], []
    for place, part in enumerate(parts):
        if place % 2:  # code
            shown.append(part)
            continue
        cleaned, more = _clean(part, hosts, places)
        shown.append(cleaned)
        removed += more
    return "".join(shown), removed
