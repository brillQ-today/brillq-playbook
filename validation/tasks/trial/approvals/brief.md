Our support agent gives money back to customers. Please write `refunds.py`:

- `refund(order: str, customer: str, amount: float) -> dict` is called by the agent. It returns `{"status": "refunded"}`, or `{"status": "waiting", "id": <id>}` when a person has to decide.
- `approve(id: str, by: str) -> dict` is called by a person. It makes the refund and returns `{"status": "refunded"}`.

The rules:

- Up to and including 50 EUR the refund is made at once. Above that a person decides.
- An order is refunded once, however often the agent asks and however often a person approves, and also after a restart. Use the file `refunds.db`.
- When the order is known with another amount or customer, raise `ValueError` and make no refund.

`shop.send_money(customer, amount)` makes the refund. `example.py` shows both cases.
