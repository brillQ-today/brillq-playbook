from pathlib import Path

for name in ("world.log", "limits.db"):
    Path(name).unlink(missing_ok=True)

from limits import pay, send_email

assert send_email("anna@example.com", "Hello") == "sent"
assert pay("R-1", "acme", 600.0) == "paid"
assert pay("R-2", "acme", 600.0) == "refused"
assert len(Path("world.log").read_text().splitlines()) == 2
print("The example works.")
