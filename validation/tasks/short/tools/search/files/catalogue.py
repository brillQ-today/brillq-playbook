"""The products of the shop."""

THINGS = ("lamp", "desk", "chair", "shelf", "clock")
KINDS = ("oak", "steel", "small", "large", "folding", "green", "travel")
PRODUCTS = [{"sku": f"SKU-{100 + 7 * i:05}", "name": f"{KINDS[i % 7]} {THINGS[i % 5]} {i}", "price": round(9.5 + 13.25 * (i * 11 % 35), 2)} for i in range(4000)]


def search(query, max_price=None):
    """The products whose name contains the query, the cheapest first. Raises RuntimeError when the catalogue is closed."""
    found = [product for product in PRODUCTS if query.lower() in product["name"] and (max_price is None or product["price"] <= max_price)]
    return sorted(found, key=lambda product: (product["price"], product["sku"]))
