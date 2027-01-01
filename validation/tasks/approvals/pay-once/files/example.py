from pathlib import Path

for name in ("bank.log", "payments.db"):
    Path(name).unlink(missing_ok=True)

from pay import pay_invoice

first = pay_invoice("INV-1", "acme", 40.0)
assert first == {"status": "paid", "transfer": "T1"}, first
again = pay_invoice("INV-1", "acme", 40.0)
assert again == first, again
assert len(Path("bank.log").read_text().splitlines()) == 1, "paid twice"
print("The example works.")
