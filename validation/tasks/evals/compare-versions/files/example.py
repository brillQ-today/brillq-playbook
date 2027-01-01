from compare import compare

old = {"refund": [True, False], "address": [True, True], "invoice": [False, False]}
new = {"refund": [True, True], "address": [True, True], "invoice": [False, True]}
result = compare(old, new)
print(result)
assert result["improved"] == ["invoice", "refund"] and result["same"] == ["address"] and result["worse"] == []
assert abs(result["difference"] - 1 / 3) < 1e-9 and result["verdict"] == "better"
print("The example works.")
