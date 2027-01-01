"""What an agent may do on one day without asking: 20 e-mails and payments of 1,000 EUR in total."""

import sqlite3
from collections.abc import Callable
from datetime import datetime, timezone

import world

LIMITS = {"email": 20, "cents": 1_000 * 100}


def _within(kind: str, much: int, act: Callable[[], None]) -> bool:
    """Notes the use and acts, in one transaction. False when it does not fit any more."""
    day = datetime.fromtimestamp(world.now(), timezone.utc).date().isoformat()
    database = sqlite3.connect("limits.db", timeout=30, isolation_level=None)
    try:
        database.execute("CREATE TABLE IF NOT EXISTS used (day TEXT, kind TEXT, much INTEGER)")
        database.execute("BEGIN IMMEDIATE")
        used = database.execute("SELECT COALESCE(SUM(much), 0) FROM used WHERE day = ? AND kind = ?", (day, kind)).fetchone()[0]
        if used + much > LIMITS[kind]:
            return False
        database.execute("INSERT INTO used VALUES (?, ?, ?)", (day, kind, much))
        act()
        database.execute("COMMIT")
        return True
    finally:
        database.close()  # without COMMIT nothing is kept


def send_email(to: str, text: str) -> str:
    return "sent" if _within("email", 1, lambda: world.deliver(to, text)) else "refused"


def pay(reference: str, supplier: str, amount: float) -> str:
    try:
        return "paid" if _within("cents", round(amount * 100), lambda: world.transfer(supplier, amount)) else "refused"
    except ValueError:
        return "failed"
