import csv

from overview import overview

with open("people.csv", "w", newline="") as file:
    csv.writer(file).writerows([["name", "age", "city"], ["Ada", 36, "London"], ["Alan", 41, "London"], ["Grace", 85, ""]])
text = overview("people.csv")
print(text)
assert isinstance(text, str) and "age" in text
