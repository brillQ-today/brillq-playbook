import csv
import json
from decimal import Decimal
from pathlib import Path


def report():
    return json.loads(Path("report.json").read_text())


def orders():
    """Every order once, with the amount worked out from quantity and unit price."""
    with open("orders.csv", newline="") as file:
        rows = list(csv.DictReader(file))
    once = {tuple(row.values()): row for row in rows}.values()
    return rows, [{**row, "right": int(row["quantity"]) * Decimal(row["unit_price"])} for row in once]


def sums(key):
    found = {}
    for row in orders()[1]:
        found[key(row)] = found.get(key(row), 0) + row["right"]
    return found


def check_the_number_of_rows():
    """The number of rows is right."""
    assert report()["rows"] == len(orders()[0]), report()["rows"]


def check_repeated_rows():
    """The number of rows that repeat an earlier one is right."""
    rows, once = orders()
    assert report()["repeated"] == len(rows) - len(once), report()["repeated"]


def check_missing_values():
    """The columns with missing values are named, each with the right number, and no others."""
    rows, _ = orders()
    expected = {name: count for name in rows[0] if (count := sum(row[name] in ("", "n/a") for row in rows))}
    assert report()["missing"] == expected, report()["missing"]


def check_wrong_amounts():
    """Exactly the orders with a wrong amount are named."""
    expected = {row["order_id"] for row in orders()[1] if Decimal(row["amount"]) != row["right"]}
    assert set(report()["wrong_amounts"]) == expected and len(report()["wrong_amounts"]) == len(expected), report()["wrong_amounts"]


def check_the_revenue_of_every_month():
    """The revenue of every month is right to the cent."""
    expected = sums(lambda row: row["placed_at"][:7])
    found = report()["revenue"]
    assert set(found) == set(expected), found
    wrong = {month: found[month] for month in expected if abs(found[month] - float(expected[month])) > 0.006}
    assert not wrong, wrong


def check_the_best_country():
    """The country with the highest revenue is right."""
    found = sums(lambda row: row["country"])
    found.pop("", None)
    assert report()["best_country"] == max(found, key=found.get), report()["best_country"]


def check_the_day_of_the_jump():
    """The day from which on there are twice as many orders is right."""
    assert report()["twice_as_many_since"] == "2026-04-14", report()["twice_as_many_since"]
