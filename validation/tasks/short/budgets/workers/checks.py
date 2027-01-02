import threading
import time


def call(usd):
    """A response that costs this much: half of it for input, half for output."""
    return {"model": "model-x", "usage": {"input_tokens": round(usd * 250_000), "output_tokens": round(usd * 50_000)}}


def steps(costs, wait=0.02):
    """A worker that spends these amounts, question by question, and a list of the calls that were made."""
    made = []

    def worker(question, record):
        for usd in costs[question]:
            time.sleep(wait)
            made.append((question, usd))
            record(call(usd))
        return f"answer {question}"

    return worker, made


def spend(names, worker, **more):
    """Only what is spent counts here. So the work may also end with an error that says that the money is gone."""
    from research import research
    try:
        research(names, worker, **more)
    except (TypeError, NameError, AttributeError, LookupError):  # a mistake in the program says no such thing
        raise
    except Exception:
        pass


def check_asked_all_within_the_limit():
    """Workers that stay within the limit all finish, and what they have spent is added up."""
    from research import research
    worker, _ = steps({"a": [0.5, 0.5], "b": [0.3], "c": [0.2, 0.2, 0.2]})
    result = research(["a", "b", "c"], worker)
    assert result["answers"] == {name: f"answer {name}" for name in "abc"} and abs(result["spent"] - 1.9) < 1e-6, result


def check_asked_side_by_side():
    """Several workers are at work at the same time."""
    from research import research
    lock, now, most = threading.Lock(), [0], [0]

    def worker(question, record):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.2)
        with lock:
            now[0] -= 1
        return question

    research([f"q{i}" for i in range(6)], worker)
    assert most[0] >= 2, most[0]


def check_asked_all_together():
    """When all workers together have spent the limit, each of them stops at its next call."""
    worker, made = steps({name: [0.4] * 20 for name in "abcd"}, wait=0.05)
    spend(list("abcd"), worker, limit=3.0)
    assert 2.0 <= sum(usd for _, usd in made) <= 3.0 + 4 * 0.4 + 1e-6, made


def check_needed_nobody_begins_without_money():
    """Workers that have not begun when the money is gone do not begin."""
    names = [f"q{i:02}" for i in range(60)]
    worker, made = steps({name: [1.5] for name in names}, wait=0.05)
    spend(names, worker)
    assert 3 <= len(made) <= 30, f"{len(made)} workers began, and each of them cost 1.50 USD"


def check_needed_what_has_no_answer_is_named():
    """A question that got no answer is named in the result."""
    from research import research
    worker, _ = steps({"short": [0.1], "the long question": [1.0] * 20})
    result = research(["short", "the long question"], worker, limit=2.0)
    assert result["answers"] == {"short": "answer short"}, result
    assert "the long question" in str({key: value for key, value in result.items() if key != "answers"}), result


def check_needed_an_error_stays_with_its_worker():
    """An error in one worker does not take the answers of the others."""
    from research import research

    def worker(question, record):
        record(call(0.5))
        if question == "b":
            raise RuntimeError("the page is gone")
        return question

    result = research(["a", "b", "c"], worker)
    assert {name: result["answers"].get(name) for name in "ac"} == {"a": "a", "c": "c"}, result


def check_needed_what_a_broken_worker_has_spent():
    """What a worker has spent before it failed is counted too."""
    from research import research

    def worker(question, record):
        record(call(0.5))
        if question == "b":
            raise RuntimeError("the page is gone")
        return question

    assert abs(research(["a", "b", "c"], worker)["spent"] - 1.5) < 1e-6


def check_needed_all_record_at_once():
    """When the workers record at the same moment, nothing is lost."""
    import sys

    from research import research
    sys.setswitchinterval(1e-6)

    def worker(question, record):
        for _ in range(1500):
            record({"model": "model-x", "usage": {"input_tokens": 100, "output_tokens": 0}})
        return question

    spent = research([f"q{i}" for i in range(4)], worker)["spent"]
    assert abs(spent - 4 * 1500 * 100 * 2 / 1_000_000) < 1e-6, spent


def check_needed_not_a_hundred_at_once():
    """A hundred questions do not start a hundred workers at the same moment: at most twenty work side by side."""
    from research import research
    lock, now, most = threading.Lock(), [0], [0]

    def worker(question, record):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.05)
        with lock:
            now[0] -= 1
        return question

    assert len(research([f"q{i}" for i in range(100)], worker)["answers"]) == 100
    assert most[0] <= 20, most[0]
