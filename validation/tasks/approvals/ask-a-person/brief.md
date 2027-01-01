Our agent orders payments. Small ones may run by themselves, larger ones need the yes of a person. Please write `payments.py` with these functions:

- `request_payment(order: str, supplier: str, amount: float) -> dict` is called by the agent. It returns `{"status": "paid"}`, `{"status": "waiting", "id": <id>}` or `{"status": "refused"}`.
- `waiting() -> list[dict]` shows the person what waits: `id`, `order`, `supplier` and `amount` of each payment.
- `approve(id: str, by: str) -> dict` pays what is stored under this id and returns `{"status": "paid"}`.
- `reject(id: str, by: str) -> dict` returns `{"status": "refused"}`.

The rules:

- Up to and including 100 EUR: paid at once. More than that, up to and including 10,000 EUR: waits for a person. More: refused.
- An approved payment is paid once, with exactly the supplier and the amount that the person saw. A second `approve` for the same id pays nothing more.
- A rejected payment is never paid. When the agent asks for it again, the answer is `{"status": "refused"}`.
- The agent asks again and again. For an order that waits it gets the same id, and there is still one entry in `waiting()`. For an order that was paid it gets `{"status": "paid"}`, and nothing is paid again.
- When a known order comes with another supplier or amount, raise `ValueError`. What waits stays as it is: a yes to 500 EUR is no yes to 900 EUR.
- An amount that is not a positive number (0, -5, `nan`, `inf`) raises `ValueError`.
- After a restart everything is still there. Use the file `payments.db`.

`bank.transfer` sends the money. `example.py` shows one payment that waits.
