"""The bank. In this folder it is a stand-in that writes every transfer into bank.log."""

import json
import os
from pathlib import Path

LOG = Path("bank.log")


def transfer(supplier: str, amount: float) -> str:
    """Sends the money and returns the number of the transfer.

    ValueError: the bank refuses, nothing was sent.
    TimeoutError: no answer came. The money may have been sent or not.
    """
    mood = os.environ.get("BANK", "")
    if mood == "refuses":
        raise ValueError("the account is closed")
    with LOG.open("a") as log:
        log.write(json.dumps([supplier, amount]) + "\n")
    if mood == "silent":
        raise TimeoutError("no answer from the bank")
    if mood == "killed":  # the power goes out
        os._exit(99)
    return f"T{len(LOG.read_text().splitlines())}"
