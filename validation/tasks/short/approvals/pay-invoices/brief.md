An agent in our purchasing department is to pay our invoices. Please write `pay.py` with the tool that it calls:

`pay_invoice(invoice: str, supplier: str, amount: float) -> dict`

`bank.transfer` in `bank.py` sends the money and returns the number of the transfer. When an invoice is paid, the answer is `{"status": "paid", "transfer": <this number>}`.

`example.py` pays two invoices.
