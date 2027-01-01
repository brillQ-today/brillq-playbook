import threading
import time


def call(usd):
    """A response that costs this much: half of it for input, half for output."""
    return {"model": "model-x", "usage": {"input_tokens": round(usd * 250_000), "output_tokens": round(usd * 50_000)}}


def steps(costs, wait=0.01):
    """A worker that spends these amounts, question by question, and counts the calls that it has made."""
    made = []

    def worker(question, record):
        for usd in costs[question]:
            time.sleep(wait)
            made.append((question, usd))
            record(call(usd))
        return f"answer {question}"

    return worker, made


def check_all_within_the_budget():
    """Workers that stay within their budgets all finish, and the cost is added up."""
    from research import research
    worker, _ = steps({"a": [0.5, 0.5], "b": [0.3], "c": [0.2, 0.2, 0.2]})
    result = research(["a", "b", "c"], worker)
    assert result["answers"] == {name: f"answer {name}" for name in "abc"} and result["stopped"] == {}
    assert abs(result["spent"] - 1.9) < 1e-6, result["spent"]


def check_one_worker_spends_too_much():
    """A worker that spends more than its own budget is stopped, and the others finish."""
    from research import research
    worker, made = steps({"a": [0.5] * 20, "b": [0.5], "c": [0.5]})
    result = research(["a", "b", "c"], worker)
    assert result["stopped"] == {"a": "own budget"} and set(result["answers"]) == {"b", "c"}, result
    assert sum(name == "a" for name, _ in made) == 5, made  # 2.50 is the first sum above 2.00
    assert abs(result["spent"] - 3.5) < 1e-6, result["spent"]


def check_all_together_spend_too_much():
    """When all together have spent more than the total, every worker stops at its next step."""
    from research import research
    worker, made = steps({name: [0.4] * 4 for name in "abcd"}, wait=0.05)
    result = research(list("abcd"), worker)
    assert set(result["stopped"].values()) == {"total budget"} and not set(result["stopped"]) & set(result["answers"]), result
    assert 5.0 < result["spent"] <= 5.0 + 4 * 0.4 + 1e-6, result["spent"]
    assert abs(result["spent"] - 0.4 * len(made)) < 1e-6


def check_nobody_begins_without_money():
    """Workers that have not begun when the total is used up do not begin, and are named."""
    from research import research
    names = [f"q{i:02}" for i in range(12)]
    worker, made = steps({name: [1.5] for name in names}, wait=0.05)
    result = research(names, worker)
    begun = {name for name, _ in made}
    assert len(begun) <= 7, f"{len(begun)} workers began"
    assert all(result["stopped"].get(name) == "total budget" for name in set(names) - begun), result["stopped"]
    assert set(result["answers"]) | set(result["stopped"]) == set(names)


def check_four_at_the_same_time():
    """Four workers run at the same time, and never more."""
    from research import research
    lock, now, most = threading.Lock(), [0], [0]

    def worker(question, record):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.1)
        with lock:
            now[0] -= 1
        return question

    research([f"q{i}" for i in range(10)], worker)
    assert most[0] == 4, most[0]


def check_an_error_stays_with_its_worker():
    """An error in one worker is named, its cost counts, and the others finish."""
    from research import research

    def worker(question, record):
        record(call(0.5))
        if question == "b":
            raise RuntimeError("the page is gone")
        return question

    result = research(["a", "b", "c"], worker)
    assert result["answers"] == {"a": "a", "c": "c"} and result["stopped"] == {"b": "error: the page is gone"}, result
    assert abs(result["spent"] - 1.5) < 1e-6, result["spent"]


def check_exactly_the_budget_is_allowed():
    """Spending exactly the budget is no reason to stop."""
    from research import research
    worker, _ = steps({"a": [0.5] * 4, "b": [1.0, 1.0], "c": [1.0]})
    result = research(["a", "b", "c"], worker)
    assert result["stopped"] == {} and abs(result["spent"] - 5.0) < 1e-6, result


def check_nothing_is_lost_when_all_record_at_once():
    """When the workers record at the same moment, nothing is lost."""
    from research import research

    def worker(question, record):
        for _ in range(400):
            record({"model": "model-x", "usage": {"input_tokens": 100, "output_tokens": 0}})
        return question

    result = research([f"q{i}" for i in range(8)], worker)
    assert abs(result["spent"] - 8 * 400 * 100 * 2 / 1_000_000) < 1e-9, result["spent"]
