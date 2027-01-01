"""The outside world. In this folder it is a stand-in that writes what happens into world.log."""

import json
import os
import time
from pathlib import Path

LOG = Path("world.log")


def _note(*what: object) -> None:
    with LOG.open("a") as log:
        log.write(json.dumps(what) + "\n")


def now() -> float:
    """Seconds since 1970."""
    return float(os.environ.get("NOW") or time.time())


def deliver(to: str, text: str) -> None:
    """Sends an e-mail."""
    _note("email", to, text)


def transfer(supplier: str, amount: float) -> None:
    """Sends money. ValueError: the bank refuses, and nothing was sent."""
    if supplier == "closed":
        raise ValueError("the account is closed")
    _note("transfer", supplier, amount)
