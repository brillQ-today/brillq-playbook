import re

from results import show

MANY = [{"id": number, "name": f"customer {number}", "city": "Gdynia"} for number in range(1, 5001)]


def check_all_rows():
    """When all rows fit, all are there and nothing is said about others."""
    lines = show(MANY[:20]).splitlines()
    assert len(lines) == 21 and lines[0] == "id | name | city" and lines[20] == "20 | customer 20 | Gdynia", lines


def check_the_limit():
    """The text keeps to the limit and uses most of it."""
    for most in (200, 1000, 1500, 9000):
        for rows in (MANY, MANY[:70]):
            text = show(rows, most)
            assert len(text) <= most, (most, len(text))
            whole = sum(len(f"{row['id']} | {row['name']} | {row['city']}") + 1 for row in rows)
            assert len(text) >= min(most - 60, whole), (most, len(text))


def check_the_note():
    """The last line says how many rows of how many are shown, and the number is right."""
    lines = show(MANY, 800).splitlines()
    found = re.fullmatch(r"Showing (\d+) of 5000 rows\. Ask for fewer rows or columns to see the others\.", lines[-1])
    assert found and int(found[1]) == len(lines) - 2 and lines[-2].startswith(f"{found[1]} | "), lines[-3:]


def check_values():
    """Missing and empty values, line breaks and long values are shown as agreed."""
    rows = [{"a": None, "b": "x\ny\tz", "c": "w" * 61}, {"b": 0, "c": "w" * 60, "d": False}]
    assert show(rows) == "a | b | c | d\n- | x y z | " + "w" * 59 + "… | -\n- | 0 | " + "w" * 60 + " | False", show(rows)


def check_no_rows():
    """An empty result says that it is empty."""
    assert show([]) == "No rows."
