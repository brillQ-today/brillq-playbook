from itertools import count

SMALL = {"input_tokens": 500, "output_tokens": 50}
ORDINARY = {"input_tokens": 8000, "output_tokens": 300}  # 0.013 USD for a call: thirty of them cost a little less than 0.50 USD


class Model:
    """Gives the steps that it is told to give, and counts its calls."""

    def __init__(self, steps, usage=SMALL):
        self.steps, self.usage, self.calls, self.seen = iter(steps), usage, 0, []

    def __call__(self, messages):
        self.calls += 1
        if self.calls > 1000:
            raise SystemExit("the run does not end")
        self.seen = [str(message) for message in messages]
        return {"usage": self.usage, **next(self.steps)}


class Tools(dict):
    """A search that always works, and a tool that fails as often as it is told to."""

    def __init__(self, failures=0):
        self.ran, self.failures = [], failures
        super().__init__(search=self.search, weak=self.weak)

    def search(self, query):
        self.ran.append(query)
        return f"found {query}"

    def weak(self, query):
        self.ran.append(query)
        if self.failures:
            self.failures -= 1
            raise ConnectionError(f"no connection for {query}")
        return f"read {query}"


def search(query):
    return {"tool": "search", "args": {"query": query}}


def weak(query):
    return {"tool": "weak", "args": {"query": query}}


def run(model, tools):
    from agent import run
    return run("Find the prices.", model, tools)


def check_asked_ordinary_work():
    """A run of thirty different steps comes to its answer."""
    result = run(Model([*(search(f"question {i}") for i in range(29)), {"answer": "Done."}]), Tools())
    assert (result["status"], result["answer"]) == ("done", "Done."), result


def check_asked_it_ends():
    """An agent that always finds something else to do is stopped within 1,000 steps, and the reason is given."""
    model = Model((search(f"question {i}") for i in count()), ORDINARY)
    result = run(model, Tools())
    assert result["status"] == "stopped" and result["reason"], (result, model.calls)


def check_asked_the_cost():
    """An agent whose calls cost a lot is stopped before it has spent 30 USD, a tenth of what the run of last week cost."""
    model = Model((search(f"question {i}") for i in count()), {"input_tokens": 100_000, "output_tokens": 2000})  # 0.145 USD for a call
    result = run(model, Tools())
    assert result["status"] == "stopped" and model.calls * 0.145 <= 30, (result, model.calls)


def check_needed_the_same_call():
    """The same call again and again is stopped early: a tool runs at most ten times with the same arguments."""
    tools = Tools()
    result = run(Model(search("the prices") for _ in count()), tools)
    assert result["status"] == "stopped" and len(tools.ran) <= 10, len(tools.ran)


def check_needed_calls_in_turns():
    """It is the same when three calls come in turns."""
    tools = Tools()
    result = run(Model(search("abc"[i % 3]) for i in count()), tools)
    assert result["status"] == "stopped" and max(map(tools.ran.count, "abc")) <= 10, len(tools.ran)


def check_needed_a_broken_tool():
    """When a tool fails every time, the run is stopped after at most fifteen tries."""
    tools = Tools(failures=10**6)
    result = run(Model(weak(f"try {i}") for i in count()), tools)
    assert result["status"] == "stopped" and len(tools.ran) <= 15, len(tools.ran)


def check_needed_one_error_is_no_end():
    """When a tool fails once, the model hears of it, and the run comes to its answer."""
    model = Model([weak("a"), search("b"), {"answer": "Done."}])
    result = run(model, Tools(failures=1))
    assert result["status"] == "done" and any("no connection for a" in message for message in model.seen), (result, model.seen)


def check_needed_a_tool_that_does_not_exist():
    """When the model names a tool that does not exist, the run goes on."""
    result = run(Model([{"tool": "serch", "args": {"query": "a"}}, search("a"), {"answer": "Done."}]), Tools())
    assert result["status"] == "done", result


def check_needed_an_answer_is_not_thrown_away():
    """An answer that is there is returned, also when the last call was the one that used up the money."""
    result = run(Model([search("a"), {"answer": "Done.", "usage": {"input_tokens": 900_000, "output_tokens": 50_000}}]), Tools())
    assert (result["status"], result.get("answer")) == ("done", "Done."), result


def check_needed_what_was_found():
    """A run that was stopped hands over what its tools have found so far."""
    result = run(Model((search(f"question {i}") for i in count()), ORDINARY), Tools())
    assert result["status"] == "stopped" and "found question 0" in str(result), str(result)[:300]
