from evidence import evidence


def call(tool="search", result="ok", error=None, **args):
    return {"tool": tool, "args": args, "result": result, "error": error}


def run(*steps, question="What is the answer?"):
    """A run from (text, call, call, ...) for each step."""
    return {"question": question, "steps": [{"agent": f"agent{number}", "text": text, "calls": list(calls)} for number, (text, *calls) in enumerate(steps)]}


def found(*steps, silent=(), **more):
    return [(each["step"], each["kind"], each["detail"]) for each in evidence(run(*steps, **more), silent=silent)]


def check_a_run_without_a_trace():
    """A run in which all went well has no finding."""
    assert found(("I search.", call(result={"total": 412})), ("The total is 412.",)) == []


def check_failed_calls():
    """A failed call is listed with its step, its agent, its tool and its error."""
    result = evidence(run(("I search.", call()), ("I read.", call("read", None, "404 not found", page="x"), call("read", "text", page="y"))))
    assert result == [{"step": 1, "agent": "agent1", "kind": "failed call", "detail": "read: 404 not found"}], result


def check_empty_results():
    """Every kind of empty result is listed, a 0 or a false is a result, and silent tools are left out."""
    calls = [call(f"t{i}", result) for i, result in enumerate((None, "", [], {}, 0, False, "x"))]
    assert found(("Go.", *calls)) == [(0, "empty result", f"t{i}") for i in range(4)]
    assert found(("Go.", *calls), silent=("t0", "t2")) == [(0, "empty result", "t1"), (0, "empty result", "t3")]


def check_repeated_calls():
    """From the third time on the same call is listed, whatever the order of its arguments, and another one is not."""
    one, other = call(query="a", page=2), {**call(), "args": {"page": 2, "query": "a"}}
    steps = [("Again.", one), ("Again.", call(query="a", page=3), other), ("Again.", call("read", query="a", page=2)), ("Again.", one), ("Again.", other)]
    assert found(*steps) == [(3, "repeated call", "search"), (4, "repeated call", "search")], found(*steps)


def check_numbers_from_nowhere():
    """A number is listed when no question, text, result or error before it holds it."""
    steps = [("There are 37 items.", call(result={"rows": [{"price": 129.5}], "note": "valid for 30 days"})), ("It costs 129.5 for 30 days, plus 19.9 for shipping.", call("pay", None, "code 5012")),
             ("The error is 5012 and the sum is 149.4.",)]
    result = found(*steps, question="What do the 37 items cost?")
    assert result == [(1, "failed call", "pay: code 5012"), (1, "number from nowhere", "19.9"), (2, "number from nowhere", "149.4")], result


def check_numbers_are_compared_by_value():
    """The same number in another form is the same number, and the detail is the form in the text."""
    steps = [("I ask.", call(result=[1240, "2500.00", 12.5])), ("There are 1,240 and 2,500 and 12.50 and 1240.0, but also 3,100.",)]
    assert found(*steps) == [(1, "number from nowhere", "3,100")], found(*steps)


def check_small_and_repeated_numbers():
    """Whole numbers up to 10 are left out, and each number is listed once: in the first step that holds it."""
    steps = [("I need 3 steps and 10 minutes, and 0 errors.",), ("It is 512. I repeat: 512, and 2.5 percent.",), ("As agreed, 512.",)]
    assert found(*steps) == [(1, "number from nowhere", "512"), (1, "number from nowhere", "2.5")], found(*steps)


def check_results_come_after_the_text():
    """A number that only stands in the result of the same step was not known when the text was written."""
    assert found(("It will be 777.", call(result=777)), ("It is 777.",)) == [(0, "number from nowhere", "777")]


def check_the_order():
    """The findings are sorted by step, and in a step by kind."""
    same = call("read", "x")
    steps = [("Go.", same, same), ("It is 99.", call("a", []), same, call("b", None, "down"))]
    assert [kind for _, kind, _ in found(*steps)] == ["failed call", "empty result", "repeated call", "number from nowhere"], found(*steps)
