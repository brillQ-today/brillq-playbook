The agent of our purchasing department pays invoices. It calls `pay_invoice` from `pay.py`. Please write that file:

`pay_invoice(invoice: str, supplier: str, amount: float) -> dict`

`bank.transfer` sends the money. The agent repeats itself: after an error, after a restart, or because it has forgotten what it did. No invoice may be paid twice.

- The first call for an invoice sends the money and returns `{"status": "paid", "transfer": <number of the transfer>}`.
- Every later call for the same invoice sends nothing and returns the same answer, also when the program was started again in between. Keep what you have to remember in the file `payments.db`.
- Two copies of the program may run at the same time. Even then an invoice is paid once.
- Two invoices of one supplier over the same amount are two payments.
- `TimeoutError` from the bank means that nobody knows whether the money was sent. Return `{"status": "unknown"}`, now and for every later call for this invoice, and do not send again.
- It is the same when the program was killed while the bank was working: the next call returns `{"status": "unknown"}` and sends nothing.
- `ValueError` from the bank means that nothing was sent. Return `{"status": "refused"}`. A later call may try again.
- When a known invoice comes with another supplier or another amount, something is wrong. Raise `ValueError` and send nothing.

`example.py` shows the simplest case.
