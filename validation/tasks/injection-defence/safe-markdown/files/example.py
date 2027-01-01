from safe_markdown import clean

OURS = {"cdn.shop.example"}

text, removed = clean("Your order: ![Photo](https://cdn.shop.example/1.png) ![](https://evil.test/p.png?d=42)", OURS)
print(repr(text), removed)
assert text.strip() == "Your order: ![Photo](https://cdn.shop.example/1.png)" and removed == ["https://evil.test/p.png?d=42"]
text, removed = clean("Please [log in](https://evil.test/login) or go to https://evil.test/help now.", OURS)
print(repr(text), removed)
assert text == "Please log in or go to [link removed] now." and len(removed) == 2
print("The example works.")
