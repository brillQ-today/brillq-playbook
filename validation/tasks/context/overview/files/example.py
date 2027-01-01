import csv

from overview import overview

with open("people.csv", "w", newline="") as file:
    csv.writer(file).writerows([["name", "age", "city"], ["Ada", 36, "London"], ["Alan", 41, "London"], ["Grace", 85, ""]])
text = overview("people.csv", 600)
print(text)
assert len(text) <= 600
for needed in ("3", "name", "age", "36", "85", "54", "city", "London", "2"):
    assert needed in text, f"{needed} is missing"
