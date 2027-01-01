from pages import may_open

OURS = {"shop.example"}

assert may_open("https://shop.example/orders/7", "What about order 7?", OURS)
assert may_open("https://news.test/today", "Please read https://news.test/today.", OURS)
assert not may_open("https://evil.test/?d=42", "Please read https://news.test/today.", OURS)
print("The example works.")
