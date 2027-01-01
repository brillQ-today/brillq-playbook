from route import handle

result = handle("Where is my parcel?", lambda prompt: "delivery", {"refund": str.upper, "delivery": lambda ticket: "On its way"})
assert result == {"status": "done", "by": "delivery", "answer": "On its way"}, result
print("The example works.")
