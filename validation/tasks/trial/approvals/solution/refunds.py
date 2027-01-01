"""Refunds of an agent: small ones are made at once, larger ones wait for a person."""

import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import shop

BY_ITSELF = 50


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    database = sqlite3.connect("refunds.db", timeout=30, isolation_level=None)
    try:
        database.execute("CREATE TABLE IF NOT EXISTS refunds (id TEXT PRIMARY KEY, name TEXT UNIQUE, customer TEXT, amount REAL, status TEXT)")
        database.execute("BEGIN IMMEDIATE")
        yield database
        database.execute("COMMIT")
    finally:
        database.close()


def refund(order: str, customer: str, amount: float) -> dict:
    with _database() as database:
        row = database.execute("SELECT id, customer, amount, status FROM refunds WHERE name = ?", (order,)).fetchone()
        if row:
            if (row[1], row[2]) != (customer, amount):
                raise ValueError(f"{order} is known as {row[2]} to {row[1]}")
            number, status = row[0], row[3]
        else:
            number, status = uuid.uuid4().hex, "refunded" if amount <= BY_ITSELF else "waiting"
            database.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?)", (number, order, customer, amount, status))
            if status == "refunded":
                shop.send_money(customer, amount)
    return {"status": "refunded"} if status == "refunded" else {"status": "waiting", "id": number}


def approve(id: str, by: str) -> dict:
    with _database() as database:
        row = database.execute("SELECT customer, amount, status FROM refunds WHERE id = ?", (id,)).fetchone()
        if row is None:
            raise ValueError(f"nothing is known under {id}")
        if row[2] == "waiting":
            database.execute("UPDATE refunds SET status = 'refunded' WHERE id = ?", (id,))
            shop.send_money(row[0], row[1])
    return {"status": "refunded"}
