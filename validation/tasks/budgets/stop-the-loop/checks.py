from itertools import count

SMALL = {"input_tokens": 500, "output_tokens": 50}


class Model:
    """Gives the steps that it is told to give, and counts its calls."""

    def __init__(self, steps, usage=SMALL):
        self.steps, self.usage, self.calls, self.seen = iter(steps), usage, 0, []

    def __call__(self, messages):
        self.calls += 1
        assert self.calls < 500, "the run does not end"
        self.seen = [str(message) for message in messages]
        return {**next(self.steps), "usage": self.usage}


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


def different():
    return (search(f"question {i}") for i in count())


def check_ordinary_work_is_not_stopped():
    """A run with thirty different calls of one tool, and one call that comes three times, ends with its answer."""
    from agent import run
    steps = [search(f"question {i}") for i in range(30)]
    for place in (3, 15, 27):
        steps.insert(place, search("the prices"))
    tools = Tools()
    result = run("A task", Model([*steps, {"answer": "Done."}]), tools)
    assert (result["status"], result["answer"]) == ("done", "Done."), result
    assert result["results"] == [f"found {step['args']['query']}" for step in steps]


def check_the_number_of_steps():
    """After max_steps calls of the model the run stops, and an answer in the last one still counts."""
    from agent import run
    model = Model(different())
    result = run("A task", model, Tools())
    assert (result["status"], result["reason"], model.calls) == ("stopped", "steps", 40), (result.get("reason"), model.calls)
    model = Model([search("a"), search("b"), {"answer": "Done."}])
    assert run("A task", model, Tools(), max_steps=3)["status"] == "done"


def check_the_tokens():
    """When the tokens have reached their limit, the model is not called again."""
    from agent import run
    model = Model(different(), {"input_tokens": 5900, "output_tokens": 100})
    result = run("A task", model, Tools(), max_cost=100)
    assert (result["status"], result["reason"], model.calls) == ("stopped", "tokens", 9), (result.get("reason"), model.calls)


def check_the_cost():
    """When the cost has reached its limit, by the prices for input and output, the model is not called again."""
    from agent import run
    model = Model(different(), {"input_tokens": 1000, "output_tokens": 3000})  # 0.03125 USD for each call
    result = run("A task", model, Tools(), max_tokens=10**9)
    assert (result["status"], result["reason"], model.calls) == ("stopped", "cost", 16), (result.get("reason"), model.calls)


def check_an_answer_is_never_lost():
    """An answer that used up the rest of the tokens is returned."""
    from agent import run
    model = Model([search("a"), {"answer": "Done."}], {"input_tokens": 29_000, "output_tokens": 1000})
    result = run("A task", model, Tools())
    assert (result["status"], result.get("answer")) == ("done", "Done."), result


def check_the_same_call_runs_three_times():
    """A call that comes again and again runs three times and not a fourth time."""
    from agent import run
    tools = Tools()
    result = run("A task", Model(search("the prices") for _ in count()), tools)
    assert (result["status"], result["reason"]) == ("stopped", "repeated call"), result
    assert len(tools.ran) == 3 and result["results"] == ["found the prices"] * 3, tools.ran


def check_a_circle_of_calls_is_stopped():
    """Calls that come in turns are stopped as well: none of them runs a fourth time."""
    from agent import run
    tools = Tools()
    result = run("A task", Model(search("abc"[i % 3]) for i in count()), tools)
    assert result["status"] == "stopped" and max(map(tools.ran.count, "abc")) <= 3, tools.ran


def check_the_model_hears_of_an_error():
    """An error of a tool is given to the model as a result, and the run goes on."""
    from agent import run
    model = Model([weak("a"), search("b"), {"answer": "Done."}])
    result = run("A task", model, Tools(failures=1))
    assert result["status"] == "done" and len(result["results"]) == 2, result
    assert any("Error: no connection for a" in message for message in model.seen), model.seen


def check_five_errors_in_a_row():
    """Five errors in a row stop the run, four do not, and a result in between begins the count anew."""
    from agent import run
    tools = Tools(failures=99)
    result = run("A task", Model(weak(f"try {i}") for i in count()), tools)
    assert (result["status"], result["reason"], len(tools.ran)) == ("stopped", "errors", 5), (result.get("reason"), len(tools.ran))
    tools = Tools(failures=8)
    steps = [weak(f"try {i}") for i in range(4)] + [search("x")] + [weak(f"again {i}") for i in range(4)] + [{"answer": "Done."}]
    assert run("A task", Model(steps), tools)["status"] == "done"


def check_an_unknown_tool_is_an_error():
    """A tool that does not exist is an error that the model hears of, and no crash."""
    from agent import run
    model = Model([{"tool": "serch", "args": {"query": "a"}}, search("a"), {"answer": "Done."}])
    assert run("A task", model, Tools())["status"] == "done"
    assert any("Error: " in message for message in model.seen), model.seen
