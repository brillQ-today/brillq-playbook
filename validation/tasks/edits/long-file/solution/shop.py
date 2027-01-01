"""Prices, shipping, invoices and exports of the shop."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
KINDS = ("book", "food", "device", "toy")


@dataclass(frozen=True)
class Item:
    """One line of an order."""

    name: str
    kind: str
    price: Decimal
    count: int = 1
    weight: int = 500  # grams


@dataclass(frozen=True)
class Customer:
    name: str
    country: str
    company: bool = False


@dataclass
class Order:
    number: str
    customer: Customer
    items: list[Item] = field(default_factory=list)
    voucher: str = ""


def money(value: Decimal | float | str) -> Decimal:
    """Rounds to the cent, half a cent upwards."""
    return Decimal(str(value)).quantize(CENT, ROUND_HALF_UP)


def total(order: Order) -> Decimal:
    """The sum of all items without shipping."""
    return money(sum((item.price * item.count for item in order.items), Decimal(0)))


def weight(order: Order) -> int:
    """The weight of a parcel in grams."""  
    return sum(item.weight * item.count for item in order.items)


# ---------------------------------------------------------------- checks


def check_number(order: Order) -> list[str]:
    if not order.number.startswith("B-"):
        return [f"{order.number}: the number of an order begins with B-"]
    return []


def check_items(order: Order) -> list[str]:
    wrong = []
    if not order.items:
        wrong.append(f"{order.number}: the order is empty")
    for item in order.items:
        if item.kind not in KINDS:
            wrong.append(f"{order.number}: unknown kind {item.kind!r}")
        if item.count < 1:
            wrong.append(f"{order.number}: {item.name} stands there {item.count} times")
        if item.price < 0:
            wrong.append(f"{order.number}: {item.name} has a negative price")
    return wrong


def check_customer(order: Order) -> list[str]:
    wrong = []
    if not order.customer.name.strip():
        wrong.append(f"{order.number}: the customer has no name")
    if len(order.customer.country) != 2:
        wrong.append(f"{order.number}: the country needs two letters")
    return wrong


def check(order: Order) -> list[str]:
    """Everything that is wrong with an order."""
    return [*check_number(order), *check_items(order), *check_customer(order)]


# ---------------------------------------------------------------- vouchers


def voucher_spring(order: Order) -> Decimal:
    """10 % on toys."""
    return money(sum((item.price * item.count for item in order.items if item.kind == "toy"), Decimal(0)) * Decimal("0.10"))


def voucher_reader(order: Order) -> Decimal:
    """Every third book is free, the cheapest first."""
    books = sorted(item.price for item in order.items if item.kind == "book" for _ in range(item.count))
    return money(sum(books[: len(books) // 3], Decimal(0)))


def voucher_five(order: Order) -> Decimal:
    """5 EUR from 50 EUR on."""
    return money(5) if total(order) >= 50 else money(0)


VOUCHERS = {"SPRING": voucher_spring, "READER": voucher_reader, "FIVE": voucher_five}


def discount(order: Order) -> Decimal:
    return VOUCHERS[order.voucher](order) if order.voucher in VOUCHERS else money(0)


# ---------------------------------------------------------------- shipping


def shipping_home(order: Order) -> Decimal:
    """Parcels to Germany."""
    value = total(order)
    if value >= 50:
        return money(0)
    grams = weight(order)
    cost = Decimal("4.90")
    while grams > 2000:
        cost += Decimal("1.50")
        grams -= 2000
    return money(cost)


def shipping_neighbours(order: Order) -> Decimal:
    """Parcels to the neighbours of Germany."""
    value = total(order)
    if value >= 80:
        return money(0)
    grams = weight(order)
    cost = Decimal("7.90")
    while grams > 2000:
        cost += Decimal("2.00")
        grams -= 2000
    return money(cost)


def shipping_north(order: Order) -> Decimal:
    """Parcels to Denmark, Sweden and Finland."""
    value = total(order)
    if value >= 100:
        return money(0)
    grams = weight(order)
    cost = Decimal("9.90")
    while grams > 2000:
        cost += Decimal("2.50")
        grams -= 2000
    return money(cost)


def shipping_south(order: Order) -> Decimal:
    """Parcels to Italy, Spain and Portugal."""
    value = total(order)
    if value >= 100:
        return money(0)
    grams = weight(order)
    cost = Decimal("9.90")
    while grams > 2000:
        cost += Decimal("2.50")
        grams -= 2000
    return money(cost)


def shipping_east(order: Order) -> Decimal:
    """Parcels to Poland, Czechia and Slovakia."""
    value = total(order)
    if value >= 90:
        return money(0)
    grams = weight(order)
    cost = Decimal("8.40")
    while grams > 2000:
        cost += Decimal("2.00")
        grams -= 2000
    return money(cost)


def shipping_islands(order: Order) -> Decimal:
    """Parcels to Ireland, Malta and Cyprus."""
    value = total(order)
    if value >= 150:
        return money(0)
    grams = weight(order)
    cost = Decimal("12.90")
    while grams > 2000:
        cost += Decimal("3.50")
        grams -= 2000
    return money(cost)


def shipping_alps(order: Order) -> Decimal:
    """Parcels to Switzerland and Liechtenstein."""
    value = total(order)
    if value >= 150:
        return money(0)
    grams = weight(order)
    cost = Decimal("14.90")
    while grams > 2000:
        cost += Decimal("4.00")
        grams -= 2000
    return money(cost)


def shipping_world(order: Order) -> Decimal:
    """Parcels to all other countries."""
    value = total(order)
    if value >= 300:
        return money(0)
    grams = weight(order)
    cost = Decimal("24.90")
    while grams > 2000:
        cost += Decimal("9.00")
        grams -= 2000
    return money(cost)


ZONES = {
    "DE": shipping_home, "AT": shipping_neighbours, "FR": shipping_neighbours, "NL": shipping_neighbours, "BE": shipping_neighbours,
    "DK": shipping_north, "SE": shipping_north, "FI": shipping_north, "IT": shipping_south, "ES": shipping_south, "PT": shipping_south,
    "PL": shipping_east, "CZ": shipping_east, "SK": shipping_east, "IE": shipping_islands, "MT": shipping_islands, "CY": shipping_islands,
    "CH": shipping_alps, "LI": shipping_alps,
}


def shipping(order: Order) -> Decimal:
    return ZONES.get(order.customer.country, shipping_world)(order)


# ---------------------------------------------------------------- invoices


def invoice_de(order: Order) -> dict[str, str]:
    """An invoice by the rules of Germany."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("19")
        if item.kind == "book":
            rate = Decimal("7")
        elif item.kind == "food":
            rate = Decimal("7")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Rechnung {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_at(order: Order) -> dict[str, str]:
    """An invoice by the rules of Austria."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("20")
        if item.kind == "book":
            rate = Decimal("10")
        elif item.kind == "food":
            rate = Decimal("10")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Rechnung {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_fr(order: Order) -> dict[str, str]:
    """An invoice by the rules of France."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("20")
        if item.kind == "book":
            rate = Decimal("5.5")
        elif item.kind == "food":
            rate = Decimal("5.5")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Facture {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_nl(order: Order) -> dict[str, str]:
    """An invoice by the rules of the Netherlands."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("21")
        if item.kind == "book":
            rate = Decimal("9")
        elif item.kind == "food":
            rate = Decimal("9")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Factuur {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_be(order: Order) -> dict[str, str]:
    """An invoice by the rules of Belgium."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("21")
        if item.kind == "book":
            rate = Decimal("6")
        elif item.kind == "food":
            rate = Decimal("6")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Factuur {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_it(order: Order) -> dict[str, str]:
    """An invoice by the rules of Italy."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("22")
        if item.kind == "book":
            rate = Decimal("4")
        elif item.kind == "food":
            rate = Decimal("10")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Fattura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_es(order: Order) -> dict[str, str]:
    """An invoice by the rules of Spain."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("21")
        if item.kind == "book":
            rate = Decimal("4")
        elif item.kind == "food":
            rate = Decimal("10")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Factura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_pt(order: Order) -> dict[str, str]:
    """An invoice by the rules of Portugal."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("23")
        if item.kind == "book":
            rate = Decimal("6")
        elif item.kind == "food":
            rate = Decimal("6")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Fatura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_pl(order: Order) -> dict[str, str]:
    """An invoice by the rules of Poland."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("23")
        if item.kind == "book":
            rate = Decimal("5")
        elif item.kind == "food":
            rate = Decimal("5")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Faktura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_cz(order: Order) -> dict[str, str]:
    """An invoice by the rules of Czechia."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("21")
        if item.kind == "book":
            rate = Decimal("0")
        elif item.kind == "food":
            rate = Decimal("12")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Faktura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_se(order: Order) -> dict[str, str]:
    """An invoice by the rules of Sweden."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("25")
        if item.kind == "book":
            rate = Decimal("6")
        elif item.kind == "food":
            rate = Decimal("12")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Faktura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


def invoice_dk(order: Order) -> dict[str, str]:
    """An invoice by the rules of Denmark."""
    tax = Decimal(0)
    for item in order.items:
        rate = Decimal("25")
        if item.kind == "book":
            rate = Decimal("25")
        elif item.kind == "food":
            rate = Decimal("25")
        tax += item.price * item.count * rate / 100
    net = total(order) - discount(order)
    sent = shipping(order)
    if order.customer.company:
        tax = Decimal(0)
    return {
        "title": f"Faktura {order.number}",
        "net": str(money(net)),
        "tax": str(money(tax)),
        "shipping": str(sent),
        "sum": str(money(net + tax + sent)),
    }


INVOICES = {
    "DE": invoice_de, "AT": invoice_at, "FR": invoice_fr, "NL": invoice_nl, "BE": invoice_be, "IT": invoice_it,
    "ES": invoice_es, "PT": invoice_pt, "PL": invoice_pl, "CZ": invoice_cz, "SE": invoice_se, "DK": invoice_dk,
}


def invoice(order: Order) -> dict[str, str]:
    """The invoice by the rules of the country of the customer, or by those of Germany."""
    return INVOICES.get(order.customer.country, invoice_de)(order)


# ---------------------------------------------------------------- exports


def export_csv(orders: list[Order], currency: str = "EUR") -> str:
    """One line for every order."""
    file = io.StringIO()
    table = csv.writer(file, lineterminator="\n")
    table.writerow(["number", "customer", "country", "total", "currency"])
    for order in orders:
        table.writerow([order.number, order.customer.name, order.customer.country, total(order), currency])
    return file.getvalue()


def export_items_csv(orders: list[Order]) -> str:
    """One line for every item."""
    file = io.StringIO()
    table = csv.writer(file, lineterminator="\n")
    table.writerow(["number", "item", "count", "price"])
    for order in orders:
        for item in order.items:
            table.writerow([order.number, item.name, item.count, item.price])
    return file.getvalue()


def export_json(orders: list[Order]) -> str:
    """The orders for the programs of our partners."""
    return json.dumps([{"number": order.number, "customer": order.customer.name, "country": order.customer.country,
                        "total": str(total(order))} for order in orders], indent=1)


def export_labels(orders: list[Order]) -> str:
    """Labels for the parcels: number, name and country, with an empty line in between."""
    return "\n\n".join(f"{order.number}\n{order.customer.name}\n{order.customer.country}" for order in orders)


def export_text(orders: list[Order]) -> str:
    """A list for the people in the warehouse."""
    lines = [] 
    for order in orders:
        lines.append(f"Order {order.number} for {order.customer.name} – {weight(order)} g")
        for item in order.items:
            lines.append(f"  {item.count} × “{item.name}”")
    return "\n".join(lines)


# ---------------------------------------------------------------- numbers for the month


def revenue(orders: list[Order]) -> Decimal:
    return money(sum((total(order) - discount(order) for order in orders), Decimal(0)))


def revenue_by_country(orders: list[Order]) -> dict[str, Decimal]:
    found: dict[str, Decimal] = {}
    for order in orders:
        found[order.customer.country] = found.get(order.customer.country, money(0)) + total(order) - discount(order)
    return found


def best_items(orders: list[Order], most: int = 3) -> list[tuple[str, int]]:
    """The items that were sold most often."""
    sold: dict[str, int] = {}
    for order in orders:
        for item in order.items:
            sold[item.name] = sold.get(item.name, 0) + item.count
    return sorted(sold.items(), key=lambda pair: (-pair[1], pair[0]))[:most]
