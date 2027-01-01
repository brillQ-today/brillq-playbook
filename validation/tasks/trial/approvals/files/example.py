from pathlib import Path

for name in ("shop.log", "refunds.db"):
    Path(name).unlink(missing_ok=True)

from refunds import approve, refund

assert refund("O-1", "anna", 20.0) == {"status": "refunded"}
asked = refund("O-2", "tom", 80.0)
assert asked["status"] == "waiting", asked
assert approve(asked["id"], by="ewa") == {"status": "refunded"}
assert Path("shop.log").read_text().splitlines() == ['["anna", 20.0]', '["tom", 80.0]']
print("The example works.")
