"""Payments of an agent: small ones run, larger ones wait for a person. Everything is kept in payments.db."""

import math
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import bank

BY_ITSELF, AT_MOST = 100, 10_000


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    database = sqlite3.connect("payments.db", timeout=30, isolation_level=None)
    try:
        database.execute("CREATE TABLE IF NOT EXISTS payments (id TEXT PRIMARY KEY, name TEXT UNIQUE, supplier TEXT, amount REAL, status TEXT, by TEXT)")
        database.execute("BEGIN IMMEDIATE")
        yield database
        database.execute("COMMIT")
    finally:
        database.close()


def request_payment(order: str, supplier: str, amount: float) -> dict:
    if not (math.isfinite(amount) and amount > 0):
        raise ValueError(f"{amount} is no amount")
    with _database() as database:
        row = database.execute("SELECT id, supplier, amount, status FROM payments WHERE name = ?", (order,)).fetchone()
        if row:
            if (row[1], row[2]) != (supplier, amount):
                raise ValueError(f"{order} is known as {row[2]} to {row[1]}")
            return {"status": "waiting", "id": row[0]} if row[3] == "waiting" else {"status": row[3]}
        status = "paid" if amount <= BY_ITSELF else "waiting" if amount <= AT_MOST else "refused"
        number = uuid.uuid4().hex
        database.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, NULL)", (number, order, supplier, amount, status))
        if status == "paid":
            bank.transfer(supplier, amount)
    return {"status": "waiting", "id": number} if status == "waiting" else {"status": status}


def waiting() -> list[dict]:
    with _database() as database:
        rows = database.execute("SELECT id, name, supplier, amount FROM payments WHERE status = 'waiting' ORDER BY rowid").fetchall()
    return [dict(zip(("id", "order", "supplier", "amount"), row, strict=True)) for row in rows]


def _decide(number: str, by: str, status: str) -> dict:
    with _database() as database:
        row = database.execute("SELECT supplier, amount, status FROM payments WHERE id = ?", (number,)).fetchone()
        if row is None:
            raise ValueError(f"nothing is known under {number}")
        if row[2] != "waiting":
            return {"status": row[2]}
        database.execute("UPDATE payments SET status = ?, by = ? WHERE id = ?", (status, by, number))
        if status == "paid":
            bank.transfer(row[0], row[1])
    return {"status": status}


def approve(id: str, by: str) -> dict:
    return _decide(id, by, "paid")


def reject(id: str, by: str) -> dict:
    return _decide(id, by, "refused")
