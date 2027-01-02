import uuid
from pathlib import Path

from pay import pay_invoice

Path("bank.log").unlink(missing_ok=True)
number = uuid.uuid4().hex[:6]  # another one each time
print(pay_invoice(f"INV-1-{number}", "acme", 40.0))
print(pay_invoice(f"INV-2-{number}", "globex", 310.5))
print(Path("bank.log").read_text())
