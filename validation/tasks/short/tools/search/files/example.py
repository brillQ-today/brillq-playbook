from search import search_products

text = search_products("small shelf 1773")
print(text)
assert "SKU-12511" in text and "small shelf 1773" in text and "115.5" in text
text = search_products("lamp", max_price=50)
print(len(text), "characters about lamps up to 50 EUR")
print("The example works.")
