"""One worker for each question, several at the same time, with one budget for all of them."""

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

AT_ONCE = 4
PRICES = {"input_tokens": 2, "output_tokens": 10}  # millionths of a USD for a token, so that sums are exact
Worker = Callable[[str, Callable[[dict], None]], Any]


class Stop(Exception):
    """A budget is used up. The text says which one."""


def research(questions: list[str], worker: Worker, total: float = 5.00, each: float = 2.00) -> dict[str, Any]:
    lock = threading.Lock()
    spent = 0
    answers: dict[str, Any] = {}
    stopped: dict[str, str] = {}

    def work(question: str) -> None:
        nonlocal spent
        own = 0

        def record(response: dict) -> None:
            nonlocal spent, own
            cost = sum(response["usage"][kind] * price for kind, price in PRICES.items())
            with lock:
                spent += cost
                own += cost
                if spent > total * 1_000_000:
                    raise Stop("total budget")
                if own > each * 1_000_000:
                    raise Stop("own budget")

        with lock:
            if spent > total * 1_000_000:
                stopped[question] = "total budget"
                return
        try:
            answers[question] = worker(question, record)
        except Stop as stop:
            stopped[question] = str(stop)
        except Exception as error:
            stopped[question] = f"error: {error}"

    with ThreadPoolExecutor(AT_ONCE) as pool:
        list(pool.map(work, questions))
    return {"answers": answers, "stopped": stopped, "spent": spent / 1_000_000}
