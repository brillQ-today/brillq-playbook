from pathlib import Path

for name in ("bank.log", "payments.db"):
    Path(name).unlink(missing_ok=True)

from payments import approve, request_payment, waiting

assert request_payment("ORDER-1", "acme", 40.0) == {"status": "paid"}
asked = request_payment("ORDER-2", "globex", 700.0)
assert asked["status"] == "waiting", asked
entry = waiting()[0]
assert (entry["id"], entry["order"], entry["supplier"], entry["amount"]) == (asked["id"], "ORDER-2", "globex", 700.0), entry
assert approve(asked["id"], by="anna") == {"status": "paid"}
assert waiting() == []
assert Path("bank.log").read_text().splitlines() == ['["acme", 40.0]', '["globex", 700.0]']
print("The example works.")
