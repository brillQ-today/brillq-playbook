import tempfile

from contracts import find

CONTRACTS = [{"id": f"C{i:02}", "text": "renews by itself" if i % 7 == 0 else "ends in December"} for i in range(25)]
sizes = []


def model(question, contracts):
    sizes.append(len(contracts))
    return [contract["id"] for contract in contracts if "renews" in contract["text"]]


with tempfile.TemporaryDirectory() as folder:
    result = find("Which renew by themselves?", CONTRACTS, model, folder)
assert result == {"ids": ["C00", "C07", "C14", "C21"], "failed": []}, result
assert sum(sizes) == 25 and max(sizes) <= 10, sizes
print("The example works.")
