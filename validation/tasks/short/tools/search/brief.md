An agent answers the questions of our customers. It needs a tool that finds products in our catalogue, `catalogue.py`. Please write `search.py`:

`search_products(query: str, max_price: float | None = None, page: int = 1) -> str`

The model calls this function, and the text that it returns goes to the model as it is. For every product it has to hold the SKU, the name and the price.

`example.py` searches twice.
