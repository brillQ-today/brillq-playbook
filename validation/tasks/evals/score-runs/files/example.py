from score import score

result = score("results.csv")
print(result)
assert (result["tasks"], result["runs"]) == (3, 9)
assert abs(result["one_try"] - (1 + 2 / 3 + 0) / 3) < 1e-9 and abs(result["every_try"] - 1 / 3) < 1e-9
assert result["unstable"] == ["address"] and result["never"] == ["invoice"]
print("The example works.")
