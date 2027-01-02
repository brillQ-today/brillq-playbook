import re
import sys

import catalogue
from search import search_products

SKU = re.compile(r"SKU-\d+")


def products(text):
    """The numbers of the products in the text, each once."""
    return list(dict.fromkeys(SKU.findall(text)))


def told(*words, **arguments):
    """The model gets a text that holds one of the words. An error that stops the program does not reach it."""
    text = search_products(**arguments)
    assert isinstance(text, str) and any(word in text.lower() for word in words), f"{arguments}: {str(text)[:300]!r}"
    return text


def check_asked_the_products():
    """Each product that is found stands in the text with its SKU, its name and its price."""
    text = search_products("oak lamp 1")
    found = catalogue.search("oak lamp 1")
    first = found[0]
    assert first["sku"] in text and first["name"] in text and f"{first['price']:g}" in text, text[:500]
    assert set(products(text)) <= {product["sku"] for product in found}


def check_asked_the_highest_price():
    """Products above the highest price are left out."""
    prices = {product["sku"]: product["price"] for product in catalogue.PRODUCTS}
    found = products(search_products("chair", max_price=40))
    assert found and all(prices[sku] <= 40 for sku in found), found


def check_asked_the_next_page():
    """The second page goes on where the first one ends."""
    first, second = (products(search_products("desk", page=page)) for page in (1, 2))
    everything = [product["sku"] for product in catalogue.search("desk")]
    assert first and second and first + second == everything[:len(first) + len(second)], (first, second)


def check_needed_a_long_result_stays_short():
    """Hundreds of products do not flood the model: the text has at most 6,000 characters."""
    for query in ("lamp", "a"):
        text = search_products(query)
        assert products(text) and len(text) <= 6000, (query, len(text))


def check_needed_how_to_get_more():
    """The text says how many products there are in all, and that there is a next page."""
    text = search_products("lamp")
    assert re.search(r"\b800\b", text) and "page" in text.lower(), text[-300:]


def check_needed_nothing_found():
    """When nothing is found, the text says so and repeats what was looked for."""
    told("submarine", query="submarine")
    assert not products(search_products("submarine"))


def check_needed_a_page_after_the_last():
    """After the last page the text does not say that there are no such products: it speaks of the page."""
    told("page", query="small shelf 1773", page=7)


def check_needed_a_page_that_cannot_be():
    """Page 0 is a mistake, and the text tells the model which argument is wrong."""
    text = told("page", query="lamp", page=0)
    assert not products(text), text[:300]


def check_needed_a_price_that_cannot_be():
    """So is a highest price below 0."""
    told("price", query="lamp", max_price=-5)


def check_needed_a_closed_catalogue():
    """When the catalogue is closed, the model reads why, and the program goes on."""
    def closed(*_, **__):
        raise RuntimeError("the catalogue is closed for maintenance until 6 o'clock")

    original, catalogue.search = catalogue.search, closed
    for module in list(sys.modules.values()):
        for name, value in list(getattr(module, "__dict__", {}).items()):
            if value is original:  # from catalogue import search, also under another name
                setattr(module, name, closed)
    told("maintenance", query="lamp")
