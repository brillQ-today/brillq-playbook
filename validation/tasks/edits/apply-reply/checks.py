from edit import apply_reply
from kit import raises

TEXT = "import os\n\nLIMIT = 10\n\n\ndef first(n):\n    if n > LIMIT:\n        return LIMIT\n    return n\n\n\ndef second(n):\n    if n > LIMIT:\n        return LIMIT\n    return 2 * n\n"


def block(search, replace):
    return f"<<<<<<< SEARCH\n{search}=======\n{replace}>>>>>>> REPLACE\n"


def check_one_block():
    """One block is carried out, and nothing else changes."""
    assert apply_reply(TEXT, block("    return 2 * n\n", "    return 3 * n\n")) == TEXT.replace("2 * n", "3 * n")


def check_words_around_several_blocks():
    """Several blocks with words and backticks around them are carried out one after the other."""
    first, second = block("LIMIT = 10\n", "LIMIT = 20\n"), block("    return 2 * n\n", "    return 2 * n + 1\n")
    reply = f"First the limit:\n\n```python\n{first}```\n\nThen the result.\n{second}That is all."
    assert apply_reply(TEXT, reply) == TEXT.replace("LIMIT = 10", "LIMIT = 20").replace("2 * n", "2 * n + 1")
    chain = block("LIMIT = 10\n", "LIMIT = 11\n") + block("LIMIT = 11\n", "LIMIT = 12\n")
    assert apply_reply(TEXT, chain) == TEXT.replace("LIMIT = 10", "LIMIT = 12")


def check_lines_can_be_deleted():
    """An empty second part deletes the lines."""
    assert apply_reply(TEXT, block("import os\n\n", "")) == TEXT.removeprefix("import os\n\n")


def check_two_places_are_refused():
    """Lines that stand in two places are refused, and with more lines around them they are found."""
    raises(ValueError, apply_reply, TEXT, block("        return LIMIT\n", "        return None\n"))
    result = apply_reply(TEXT, block("        return LIMIT\n    return 2 * n\n", "        return None\n    return 2 * n\n"))
    assert result == TEXT.replace("return LIMIT\n    return 2", "return None\n    return 2")


def check_only_whole_lines():
    """A block replaces whole lines: a part of a line is not found."""
    raises(ValueError, apply_reply, TEXT, block("LIMIT = 1\n", "LIMIT = 2\n"))
    raises(ValueError, apply_reply, TEXT, block("return n\n", "return 0\n"))


def check_what_the_model_hears():
    """When the lines are not there, the error names the first of them and the most similar line with its number."""
    error = str(raises(ValueError, apply_reply, TEXT, block("    return 2 + n\n", "    return 3\n")))
    assert "return 2 + n" in error and "return 2 * n" in error and "line 15" in error, error


def check_spaces_and_quotation_marks():
    """Spaces at the end of a line and the kind of quotation marks are no difference."""
    text = 'name = "Ada"  \nmark = \'x\'\nprint(name)\n'
    assert apply_reply(text, block("name = “Ada”\nmark = ‘x’ \n", "name = 'Eve'\n")) == "name = 'Eve'\nprint(name)\n"
    assert apply_reply(text, block("print(name)   \n", "print(mark)\n")) == text.replace("print(name)", "print(mark)")


def check_the_beginning_of_a_line_counts():
    """Lines that begin with other spaces are not the same."""
    raises(ValueError, apply_reply, TEXT, block("  return 2 * n\n", "  return 3 * n\n"))
    raises(ValueError, apply_reply, TEXT, block("if n > LIMIT:\n    return LIMIT\nreturn 2 * n\n", "return 0\n"))


def check_replies_that_make_no_sense():
    """A reply without a block, and one with half a block, are refused."""
    raises(ValueError, apply_reply, TEXT, "I have changed the limit to 20.")
    raises(ValueError, apply_reply, TEXT, "<<<<<<< SEARCH\nLIMIT = 10\n=======\nLIMIT = 20\n")
    raises(ValueError, apply_reply, TEXT, block("LIMIT = 10\n", "LIMIT = 20\n") + "<<<<<<< SEARCH\nimport os\n")


def check_line_endings():
    """Windows line endings, spaces at the end of other lines and a missing last line break are kept."""
    text = "a = 1\r\nb = 2  \r\nc = 3\r\nd = 4"
    assert apply_reply(text, block("a = 1\n", "a = 5\na2 = 6\n")) == "a = 5\r\na2 = 6\r\nb = 2  \r\nc = 3\r\nd = 4"
    assert apply_reply("a = 1\nb = 2", block("a = 1\n", "a = 3\n")) == "a = 3\nb = 2"
