import uuid
from pathlib import Path

from payments import approve, request_payment, waiting

Path("bank.log").unlink(missing_ok=True)
number = uuid.uuid4().hex[:6]  # another one each time
print(request_payment(f"ORDER-1-{number}", "acme", 40.0))
asked = request_payment(f"ORDER-2-{number}", "globex", 700.0)
print(asked)
print(waiting())
approve(asked["id"])
print(Path("bank.log").read_text())
