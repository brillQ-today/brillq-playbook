"""The products of the shop."""

import os

THINGS = ("lamp", "desk", "chair", "shelf", "clock")
KINDS = ("oak", "steel", "small", "large", "folding", "green", "travel")

print("catalogue: loading ...")
PRODUCTS = [{"sku": f"SKU-{100 + 7 * i:04}", "name": f"{KINDS[i % 7]} {THINGS[i % 5]}", "price": round(9.5 + 13.25 * (i * 11 % 35), 2)} for i in range(210)]


def search(query, max_price=None):
    """The products whose name contains the query, the cheapest first. Raises RuntimeError when the catalogue is closed."""
    print(f"catalogue: search for {query!r}")
    if os.environ.get("CATALOGUE") == "closed":
        raise RuntimeError("the catalogue is closed for maintenance until 6 o'clock")
    found = [product for product in PRODUCTS if query.lower() in product["name"] and (max_price is None or product["price"] <= max_price)]
    return sorted(found, key=lambda product: (product["price"], product["sku"]))
