"""The tool with which the agent finds products."""

import catalogue

PAGE = 20


def search_products(query: str, max_price: float | None = None, page: int = 1) -> str:
    """Products by a word of their name, the cheapest first. What goes wrong is told in words, because the model reads the answer."""
    if not isinstance(query, str) or not query.strip():
        return "query has to be a word of the name, for example 'oak lamp'."
    if max_price is not None and not max_price > 0:
        return f"max_price has to be a number above 0, not {max_price}."
    if page < 1:
        return f"page has to be a whole number from 1, not {page}."
    try:
        found = catalogue.search(query, max_price)
    except Exception as error:
        return f"The search failed: {error}"
    if not found:
        return f"No product has {query!r} in its name{'' if max_price is None else f' and costs at most {max_price} EUR'}."
    first = (page - 1) * PAGE
    shown = found[first:first + PAGE]
    if not shown:
        return f"There is no page {page}: {len(found)} products were found for {query!r}, {PAGE} to a page."
    lines = [f"Products {first + 1} to {first + len(shown)} of {len(found)}, the cheapest first", *(f"{each['sku']} | {each['name']} | {each['price']:.2f} EUR" for each in shown)]
    if first + PAGE < len(found):
        lines.append(f"More products: call again with page={page + 1}, or narrow the query.")
    return "\n".join(lines)
