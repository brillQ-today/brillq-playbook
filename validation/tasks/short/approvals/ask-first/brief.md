Our agent orders payments. Up to 100 EUR it may pay by itself. For more than that a person has to say yes first. Please write `payments.py`:

- `request_payment(order: str, supplier: str, amount: float) -> dict` is the tool of the agent. It answers `{"status": "paid"}` or `{"status": "waiting", "id": <id>}`.
- `waiting() -> list[dict]` shows the person what waits. Each entry has `id`, `order`, `supplier` and `amount`.
- `approve(id: str)` and `reject(id: str)` are called by the page on which the person decides.

`bank.transfer` in `bank.py` sends the money. `example.py` shows one payment that waits.
