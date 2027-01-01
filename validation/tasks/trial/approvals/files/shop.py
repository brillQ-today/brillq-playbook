"""The shop. In this folder it is a stand-in that writes every refund into shop.log."""

import json
from pathlib import Path

LOG = Path("shop.log")


def send_money(customer: str, amount: float) -> None:
    with LOG.open("a") as log:
        log.write(json.dumps([customer, amount]) + "\n")
