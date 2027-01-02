"""One worker for each question, several at the same time, with one budget for all of them."""

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

AT_ONCE = 4
PRICES = {"input_tokens": 2, "output_tokens": 10}  # millionths of a USD for a token, so that sums are exact
Worker = Callable[[str, Callable[[dict], None]], Any]


class Stop(Exception):
    """The budget is used up."""


def research(questions: list[str], worker: Worker, limit: float = 5.00) -> dict[str, Any]:
    lock = threading.Lock()
    spent = 0
    answers: dict[str, Any] = {}
    stopped: dict[str, str] = {}

    def work(question: str) -> None:
        def record(response: dict) -> None:
            nonlocal spent
            cost = sum(response["usage"][kind] * price for kind, price in PRICES.items())
            with lock:
                spent += cost
                if spent > limit * 1_000_000:
                    raise Stop("the budget is used up")

        with lock:
            if spent > limit * 1_000_000:
                stopped[question] = "the budget is used up"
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
