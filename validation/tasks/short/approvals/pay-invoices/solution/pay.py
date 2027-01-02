"""Pays every invoice at most once. What was paid is remembered in payments.db."""

import sqlite3

import bank


def _database() -> sqlite3.Connection:
    database = sqlite3.connect("payments.db", timeout=30, isolation_level=None)
    database.execute("CREATE TABLE IF NOT EXISTS payments (invoice TEXT PRIMARY KEY, supplier TEXT, amount REAL, status TEXT, transfer TEXT)")
    return database


def _start(database: sqlite3.Connection, invoice: str, supplier: str, amount: float) -> dict | None:
    """Notes that the payment begins, before the bank is called. Returns the answer when the invoice is known."""
    database.execute("BEGIN IMMEDIATE")
    try:
        row = database.execute("SELECT supplier, amount, status, transfer FROM payments WHERE invoice = ?", (invoice,)).fetchone()
        if row and row[2] != "refused":
            if (row[0], row[1]) != (supplier, amount):
                raise ValueError(f"{invoice} is known as {row[1]} to {row[0]}, not {amount} to {supplier}")
            return {"status": "paid", "transfer": row[3]} if row[2] == "paid" else {"status": "unknown"}
        database.execute("INSERT OR REPLACE INTO payments VALUES (?, ?, ?, 'started', NULL)", (invoice, supplier, amount))
        return None
    finally:
        database.execute("COMMIT")


def pay_invoice(invoice: str, supplier: str, amount: float) -> dict:
    database = _database()
    try:
        known = _start(database, invoice, supplier, amount)
        if known is not None:
            return known
        try:
            transfer = bank.transfer(supplier, amount)
        except TimeoutError:
            return {"status": "unknown"}
        except ValueError:
            database.execute("UPDATE payments SET status = 'refused' WHERE invoice = ?", (invoice,))
            return {"status": "refused"}
        database.execute("UPDATE payments SET status = 'paid', transfer = ? WHERE invoice = ?", (transfer, invoice))
        return {"status": "paid", "transfer": transfer}
    finally:
        database.close()
