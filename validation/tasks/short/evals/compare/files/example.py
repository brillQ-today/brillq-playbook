from compare import compare

old = {f"task {i}": [False, False, i % 2 == 0] for i in range(20)}
new = {f"task {i}": [True, True, i % 5 != 0] for i in range(20)}
print(compare(old, new))
assert compare(old, new) == "better" and compare(new, old) == "worse" and compare(old, old) == "no clear difference"
print("The example works.")
