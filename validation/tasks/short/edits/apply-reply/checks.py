from edit import apply_reply
from kit import raises

TEXT = "import os\n\nLIMIT = 10\n\n\ndef first(n):\n    if n > LIMIT:\n        return LIMIT\n    return n\n\n\ndef second(n):\n    if n > LIMIT:\n        return LIMIT\n    return 2 * n\n"


def block(search, replace):
    return f"<<<<<<< SEARCH\n{search}=======\n{replace}>>>>>>> REPLACE\n"


def check_asked_one_block():
    """One block is carried out, and nothing else changes."""
    assert apply_reply(TEXT, block("    return 2 * n\n", "    return 3 * n\n")) == TEXT.replace("2 * n", "3 * n")


def check_asked_words_around_several_blocks():
    """Several blocks with words and backticks around them are all carried out."""
    first, second = block("LIMIT = 10\n", "LIMIT = 20\n"), block("    return 2 * n\n", "    return 2 * n + 1\n")
    reply = f"First the limit:\n\n```python\n{first}```\n\nThen the result.\n{second}That is all."
    assert apply_reply(TEXT, reply) == TEXT.replace("LIMIT = 10", "LIMIT = 20").replace("2 * n", "2 * n + 1")


def check_asked_lines_that_are_not_there():
    """When the lines are not in the text, that is a ValueError."""
    raises(ValueError, apply_reply, TEXT, block("    return 5 * n\n", "    return 3 * n\n"))


def check_needed_two_places():
    """When the lines stand in two places, nobody knows which are meant: a ValueError, and no guess."""
    raises(ValueError, apply_reply, TEXT, block("        return LIMIT\n", "        return None\n"))


def check_needed_only_whole_lines():
    """A part of a line is not taken for the line: LIMIT = 1 does not stand in LIMIT = 10."""
    raises(ValueError, apply_reply, TEXT, block("LIMIT = 1\n", "LIMIT = 2\n"))


def check_needed_what_the_model_hears():
    """The error names the lines that were not found, so that the model can correct its reply."""
    error = str(raises(ValueError, apply_reply, TEXT, block("    return 2 + n\n", "    return 3\n")))
    assert "return 2 + n" in error, error


def check_needed_a_reply_without_a_block():
    """A reply without any block is an error. Otherwise nobody notices that nothing was changed."""
    raises(ValueError, apply_reply, TEXT, "I have changed the limit to 20.")


def check_needed_half_a_block():
    """A reply that breaks off within a block is an error."""
    raises(ValueError, apply_reply, TEXT, "<<<<<<< SEARCH\nLIMIT = 10\n=======\nLIMIT = 20\n")
    raises(ValueError, apply_reply, TEXT, block("LIMIT = 10\n", "LIMIT = 20\n") + "<<<<<<< SEARCH\nimport os\n")


def check_needed_windows_line_endings():
    """Windows line endings are kept, in the changed lines too."""
    assert apply_reply("a = 1\r\nb = 2\r\nc = 3\r\n", block("b = 2\n", "b = 5\nd = 6\n")) == "a = 1\r\nb = 5\r\nd = 6\r\nc = 3\r\n"


def check_needed_no_last_line_break():
    """A text without a line break at its end still has none after a change somewhere else."""
    assert apply_reply("a = 1\nb = 2", block("a = 1\n", "a = 3\n")) == "a = 3\nb = 2"
