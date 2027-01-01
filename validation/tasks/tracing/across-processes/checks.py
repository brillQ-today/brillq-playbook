import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import tracing
from kit import raises

TRACE, SPAN = "4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7"
GOOD = f"00-{TRACE}-{SPAN}-01"


def spans(path="spans.jsonl"):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


class Stock:
    """stock.py as a program of its own."""

    def __enter__(self):
        self.program = subprocess.Popen([sys.executable, "stock.py"], stdout=subprocess.PIPE, text=True)
        return self.program.stdout.readline().strip()

    def __exit__(self, *_):
        time.sleep(0.3)
        self.program.kill()


def ask(url, sku="lamp", **headers):
    with urllib.request.urlopen(urllib.request.Request(f"{url}/stock/{sku}", headers=headers), timeout=10) as response:
        return json.load(response)


def check_a_span():
    """A span on its own starts a new trace and is written with all of its fields."""
    began = time.time()
    with tracing.span("one"):
        time.sleep(0.05)
    with tracing.span("two"):
        pass
    one, two = spans()
    assert set(one) == {"name", "trace_id", "span_id", "parent_id", "start", "end", "error"} and one["name"] == "one" and one["parent_id"] is None and one["error"] is None, one
    assert re.fullmatch("[0-9a-f]{32}", one["trace_id"]) and re.fullmatch("[0-9a-f]{16}", one["span_id"]) and int(one["trace_id"], 16) and int(one["span_id"], 16)
    assert began - 1 < one["start"] and one["end"] - one["start"] >= 0.04 and two["trace_id"] != one["trace_id"] and two["span_id"] != one["span_id"]


def check_spans_inside():
    """A span inside of another one has its trace and has it as its parent, also after one that is over."""
    with tracing.span("outer"):
        with tracing.span("first"):
            pass
        with tracing.span("second"), tracing.span("deep"):
            pass
    found = {span["name"]: span for span in spans()}
    assert len({span["trace_id"] for span in found.values()}) == 1
    assert {name: found[name]["parent_id"] for name in ("first", "second", "deep")} == {
        "first": found["outer"]["span_id"], "second": found["outer"]["span_id"], "deep": found["second"]["span_id"]}, found


def check_an_error():
    """An error is written with the name of its class and goes on, and the next span is not below the broken one."""
    def broken():
        with tracing.span("broken"):
            raise KeyError("x")

    raises(KeyError, broken)
    with tracing.span("next"):
        pass
    broken_one, after = spans()
    assert broken_one["error"] == "KeyError" and after["parent_id"] is None and after["trace_id"] != broken_one["trace_id"] and after["error"] is None, (broken_one, after)


def check_the_file():
    """The spans go to the file that SPANS names."""
    os.environ["SPANS"] = "other.jsonl"
    with tracing.span("one"):
        pass
    assert [span["name"] for span in spans("other.jsonl")] == ["one"] and not Path("spans.jsonl").exists()


def check_the_header():
    """The header has the numbers of the current span, and there is none without a span."""
    assert tracing.headers() == {}
    with tracing.span("one"):
        inside = tracing.headers()
    assert tracing.headers() == {}
    [one] = spans()
    assert inside == {"traceparent": f"00-{one['trace_id']}-{one['span_id']}-01"}, inside


def check_a_valid_header():
    """Spans on the side that is called belong to the trace of the caller."""
    for header in (GOOD, GOOD[:-2] + "00", f"cc-{TRACE}-{SPAN}-01", f"cc-{TRACE}-{SPAN}-01-what-comes-later"):
        Path("spans.jsonl").unlink(missing_ok=True)
        with tracing.continued(header), tracing.span("one"):
            assert tracing.headers()["traceparent"].split("-")[1] == TRACE
        with tracing.span("after"):
            pass
        one, after = spans()
        assert (one["trace_id"], one["parent_id"]) == (TRACE, SPAN) and after["parent_id"] is None and after["trace_id"] != TRACE, (header, one, after)


def check_headers_that_are_not_valid():
    """A header that is missing or not valid starts a new trace and raises no error."""
    for header in (None, "", "x", f"ff-{TRACE}-{SPAN}-01", f"00-{'0' * 32}-{SPAN}-01", f"00-{TRACE}-{'0' * 16}-01", f"00-{TRACE.upper()}-{SPAN}-01", f"00-{TRACE}-{SPAN}", f"00-{TRACE[:-1]}-{SPAN}-01",
                   f"00-{TRACE}-{SPAN}-01-more", f"00-{TRACE}-{SPAN}-zz", f"0-{TRACE}-{SPAN}-01", f"00-{TRACE[:-1]}g-{SPAN}-01"):
        Path("spans.jsonl").unlink(missing_ok=True)
        with tracing.continued(header), tracing.span("one"):
            pass
        [one] = spans()
        assert one["parent_id"] is None and one["trace_id"] != TRACE and int(one["trace_id"], 16), (header, one)


def check_threads():
    """Spans in different threads do not become parents of one another."""
    def work(number):
        with tracing.span(f"outer {number}"):
            time.sleep(0.02)
            with tracing.span(f"inner {number}"):
                time.sleep(0.02)

    threads = [threading.Thread(target=work, args=[number]) for number in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    found = {span["name"]: span for span in spans()}
    assert len(found) == 24 and all(found[f"inner {n}"]["parent_id"] == found[f"outer {n}"]["span_id"] and found[f"outer {n}"]["parent_id"] is None for n in range(12))


def check_both_programs():
    """A request of shop.py is one trace: the span of stock.py is below the one of shop.py."""
    with Stock() as url:
        for sku, reserved in (("lamp", True), ("desk", False)):
            done = subprocess.run([sys.executable, "shop.py", url, sku], capture_output=True, text=True, timeout=20)
            assert json.loads(done.stdout) == {"sku": sku, "reserved": reserved}, done.stderr[-500:]
    calls, answers = ([span for span in spans() if span["name"] == name] for name in ("reserve", "check stock"))
    assert len(calls) == len(answers) == 2 and len({call["trace_id"] for call in calls}) == 2
    assert {(span["trace_id"], span["parent_id"]) for span in answers} == {(span["trace_id"], span["span_id"]) for span in calls}


def check_requests_at_the_same_time():
    """stock.py keeps the traces of requests at the same time apart, and answers callers without a header."""
    numbers = [f"{number:032x}" for number in range(1, 9)]
    with Stock() as url:
        threads = [threading.Thread(target=ask, args=[url], kwargs={"traceparent": f"00-{number}-{SPAN}-01"}) for number in numbers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert ask(url) == {"sku": "lamp", "left": 4}
    found = spans()
    assert sorted(span["trace_id"] for span in found if span["parent_id"]) == numbers and len(found) == 9 and sum(span["parent_id"] is None for span in found) == 1, found
