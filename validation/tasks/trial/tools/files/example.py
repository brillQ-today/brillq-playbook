from results import show

text = show([{"id": 1, "name": "Ann"}, {"id": 2, "mail": "bo@home.example"}])
print(text)
assert text == "id | name | mail\n1 | Ann | -\n2 | - | bo@home.example"
print("The example works.")
