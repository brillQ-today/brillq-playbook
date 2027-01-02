from edit import apply_reply

TEXT = "def add(a, b):\n    return a - b\n\n\ndef sub(a, b):\n    return a - b\n"
REPLY = """The first function subtracts. This is the correction:

```python
<<<<<<< SEARCH
def add(a, b):
    return a - b
=======
def add(a, b):
    return a + b
>>>>>>> REPLACE
```
"""

result = apply_reply(TEXT, REPLY)
assert result == TEXT.replace("a - b", "a + b", 1), result
print("The example works.")
