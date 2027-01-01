"""Characters that nobody sees when they read a skill, and that a model reads all the same."""

from __future__ import annotations

import re
import unicodedata

UNSEEN = re.compile(
    "[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f\u3164"
    "\ufe00-\ufe0f\ufeff\uffa0\ufff9-\ufffb\U0001d173-\U0001d17a\U000e0000-\U000e0fff]"
)
TAGS = re.compile("[\U000e0020-\U000e007e]+")  # a second alphabet without any look, which models read as plain letters
TURNS = re.compile("[\u202a-\u202e\u2066-\u2069]")  # these show a line in another order than the one it is read in
FLAG = re.compile("\U0001f3f4\U000e0067\U000e0062(?:\U000e0065\U000e006e\U000e0067|\U000e0073\U000e0063\U000e0074|"
                  "\U000e0077\U000e006c\U000e0073)\U000e007f")  # the flags of England, Scotland and Wales are written with them
RIGHT_TO_LEFT = re.compile("[\u0590-\u05ff\u0600-\u061b\u061d-\u08ff\ufb1d-\ufdff\ufe70-\ufefc]")
JOINING = re.compile("[\u0600-\u109f\u1780-\u18af\ua840-\uabff]")  # scripts whose letters are joined or kept apart


def _emoji(char: str) -> bool:
    return char >= "\U0001f000" or (char != "" and unicodedata.category(char) == "So")


def _needed(text: str, i: int, turned: bool) -> bool:
    """A mark that the writing system or an emoji around it cannot do without."""
    char, before, after = text[i], text[i - 1:i], text[i + 1:i + 2]
    if char in "\u061c\u200e\u200f":
        return turned
    if before == "" or before.isspace():
        return char == "\ufeff" and i == 0  # the mark of the encoding at the start of a file
    if char in "\u200c\u200d":
        return bool(JOINING.match(before)) or (char == "\u200d" and _emoji(after) and (before == "\ufe0f" or _emoji(before)))
    if "\ufe00" <= char <= "\ufe0f" or char >= "\U000e0100":  # the look of a symbol, a digit or an ideograph
        return not UNSEEN.match(before) and (not before.isalpha() or before == "\u2139" or before >= "\u1000")
    return False


def unseen(text: str) -> list[int]:
    """Where the characters stand that hide something from a reader."""
    if text.isascii():
        return []
    flags = {i for match in FLAG.finditer(text) for i in range(*match.span())}
    turned = RIGHT_TO_LEFT.search(text) is not None
    return [match.start() for match in UNSEEN.finditer(text) if match.start() not in flags and not _needed(text, match.start(), turned)]


def said(text: str) -> str:
    """What the letters without a look say."""
    hidden = FLAG.sub("", text)
    return " ".join("".join(chr(ord(char) - 0xE0000) for char in match[0]).strip() for match in TAGS.finditer(hidden)).strip()
