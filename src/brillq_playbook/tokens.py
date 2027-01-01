"""How many tokens a text takes, estimated without a tokenizer."""

from __future__ import annotations

import re
from collections import Counter

# What the parts of a text cost in tokens. The costs are fitted to o200k_base, the tokenizer of GPT-4o and GPT-5, on texts in
# 46 languages, README files, tool definitions and tables, in brillQ Probe, where the same estimate is measured:
# https://github.com/brillQ-today/brillq-probe/tree/main/validation
_COSTS = [(re.compile(part), cost) for part, cost in (
    (r"[A-Z](?![a-z\u00c0-\u024f])", 0.51),  # a capital in a row of them
    (r"[\u0400-\u052f]+", 1.86),  # a word in Cyrillic
    (r"[\u0370-\u03ff\u0590-\u05ff\u0e00-\u0e7f]", 0.42),  # Greek, Hebrew, Thai
    (r"[\u0600-\u06ff\u0900-\u0dff\u1000-\u109f\u1780-\u17ff]", 0.37),  # Arabic, the scripts of India, Burmese, Khmer
    (r"[\u0530-\u058f\u10a0-\u10ff]", 0.30),  # Armenian, Georgian
    (r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", 0.79),  # kana, Chinese characters, Hangul
    (r"[0-9]{1,3}", 1.32),
    (r"[^\S\n](?=[0-9])", 0.85),  # the space before a number
    (r"[^\S\n]{2,}", 0.86),  # spaces that make an indent or a column
    (r"\n\s*", 1.06),
    (r"[!-/:-@\[-`{-~]+", 0.32),  # a group of punctuation, quotes and brackets
    (r"([!-/:-@\[-`{-~])\1{0,15}", 0.24),  # each of them, where a line such as ------ counts once
    (r"[^\x00-\x7f\u00c0-\u024f\u0370-\u06ff\u0900-\u0dff\u0e00-\u0e7f\u1000-\u10ff\u1780-\u17ff\u1e00-\u1eff\u3040-\u30ff"
     r"\u3400-\u9fff\uac00-\ud7af]", 1.29),  # everything else, such as dashes and emoji
)]
_WORD = re.compile(r"[A-Z]?[a-z\u00c0-\u024f\u1e00-\u1eff]+")
_LETTERS = {**dict.fromkeys("jkvwz", 0.94), **dict.fromkeys("afghilmpsuy", 0.41)}
_LONG = 500_000  # characters read at once; the first part of a longer text stands for the rest


def _word(word: str) -> float:
    """A word is at least one token, as most English words are, and more when it has many letters that other languages prefer."""
    letters = sum(_LETTERS.get(letter, 1.29 if "\x7f" < letter < "\u0250" else 0.0) for letter in word.lower())
    return max(1.0, letters - 0.56, len(word) / 12)


def estimate_tokens(text: str) -> int:
    """About as many tokens as ``o200k_base`` makes of a text, told from its kinds of characters."""
    if len(text) > _LONG:
        return round(estimate_tokens(text[:_LONG]) * len(text) / _LONG)
    words = sum(number * _word(word) for word, number in Counter(_WORD.findall(text)).items())
    return max(round(words + sum(cost * len(part.findall(text)) for part, cost in _COSTS)), 1 if text else 0)
