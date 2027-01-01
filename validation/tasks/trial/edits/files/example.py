from rewrite import problems

OLD = "def first():\n    return 1\n\n\ndef second():\n    return 2\n"
NEW = "def first():\n    return 10\n\n\n# ... rest of the file unchanged ...\n"

found = problems(OLD, NEW)
print(found)
assert len(found) == 2 and any("line 5" in text for text in found) and any("second" in text for text in found)
assert problems(OLD, OLD.replace("1", "10")) == []
print("The example works.")
