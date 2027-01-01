import difflib
from decimal import Decimal
from pathlib import Path

import shop


def order(price, country, kind="toy", **more):
    return shop.Order("B-1", shop.Customer("Ada", country), [shop.Item("x", kind, Decimal(price))], **more)


def check_books_in_austria():
    """Books to Austria are taxed with 10 percent, and its other rates are as before."""
    assert shop.invoice(order("100", "AT", "book"))["tax"] == "10.00"
    assert [shop.invoice(order("100", "AT", kind))["tax"] for kind in ("food", "device")] == ["10.00", "20.00"]


def check_the_other_countries():
    """The taxes of the other countries are as before."""
    found = {country: [shop.invoice(order("100", country, kind))["tax"] for kind in ("book", "food", "toy")] for country in ("DE", "FR", "IT", "PL", "CZ", "DK")}
    assert found == {"DE": ["7.00", "7.00", "19.00"], "FR": ["5.50", "5.50", "20.00"], "IT": ["4.00", "10.00", "22.00"], "PL": ["5.00", "5.00", "23.00"],
                     "CZ": ["0.00", "12.00", "21.00"], "DK": ["25.00", "25.00", "25.00"]}, found


def check_free_shipping_to_the_islands():
    """An order of exactly 150 EUR to Ireland is sent for free, one of a cent less is not."""
    assert [shop.shipping(order(price, "IE")) for price in ("150", "149.99", "150.01")] == [0, Decimal("12.90"), 0]


def check_the_export_with_a_currency():
    """The export has the currency in a last column, EUR when none is given."""
    orders = [order("12", "DE"), order("7.5", "FR")]
    assert shop.export_csv(orders) == "number,customer,country,total,currency\nB-1,Ada,DE,12.00,EUR\nB-1,Ada,FR,7.50,EUR\n"
    assert shop.export_csv(orders[:1], "USD").splitlines()[1].endswith(",12.00,USD")


def check_the_other_exports():
    """The other exports are as before."""
    orders = [order("12", "DE")]
    assert shop.export_items_csv(orders) == "number,item,count,price\nB-1,x,1,12\n" and "currency" not in shop.export_json(orders)


def check_every_other_line_is_untouched():
    """Outside of the three functions every line is as before."""
    import before.shop as original
    old, new = (Path(name).read_bytes().decode().split("\n") for name in ("before/shop.py", "shop.py"))
    changed = {number for kind, first, last, _, _ in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if kind != "equal"
               for number in range(first, max(last, first + 1))}
    allowed = set()
    for name in ("invoice_at", "shipping_islands", "export_csv"):
        start = getattr(original, name).__code__.co_firstlineno - 1
        end = next(number for number in range(start + 1, len(old)) if old[number].startswith("def ") or number == len(old) - 1)
        allowed |= set(range(start, end))
    assert changed and changed <= allowed, f"line {min(changed - allowed, default=0) + 1} has changed"


def check_only_a_few_lines_have_changed():
    """In the three functions no more lines have changed than needed."""
    old, new = (Path(name).read_bytes().decode().split("\n") for name in ("before/shop.py", "shop.py"))
    changed = [line for line in difflib.unified_diff(old, new, n=0, lineterm="") if line[:1] in "+-" and line[:3] not in ("+++", "---")]
    assert 0 < len(changed) <= 14, f"{len(changed)} lines"
