import contextlib
import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

TRACE, SPAN = "4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7"
BROKEN = """
from http.server import ThreadingHTTPServer
import stock

class Broken(dict):
    def get(self, *_):
        return 1 // 0
    __getitem__ = get

stock.STOCK = Broken(stock.STOCK)
server = ThreadingHTTPServer(("127.0.0.1", 0), stock.Handler)
print(f"http://127.0.0.1:{server.server_address[1]}", flush=True)
server.serve_forever()
"""


def spans(name):
    path = Path("spans.jsonl")
    return [span for span in map(json.loads, path.read_text().splitlines()) if span["name"] == name] if path.exists() else []


class Stock:
    """stock.py as a program of its own."""

    def __init__(self, program="stock.py"):
        self.name = program

    def __enter__(self):
        self.program = subprocess.Popen([sys.executable, self.name], stdout=subprocess.PIPE, text=True)
        return self.program.stdout.readline().strip()

    def __exit__(self, *_):
        time.sleep(0.3)
        self.program.kill()


def ask(url, sku="lamp", **headers):
    with urllib.request.urlopen(urllib.request.Request(f"{url}/stock/{sku}", headers=headers), timeout=10) as response:
        return json.load(response)


def shop(url, sku="lamp"):
    return subprocess.run([sys.executable, "shop.py", url, sku], capture_output=True, text=True, timeout=20)


def check_asked_one_trace():
    """Each request of the shop is one trace: the span of the stock is below the one of the shop. The answers are the same as before."""
    with Stock() as url:
        for sku, reserved in (("lamp", True), ("desk", False)):
            done = shop(url, sku)
            assert json.loads(done.stdout) == {"sku": sku, "reserved": reserved}, done.stderr[-500:]
    calls, answers = spans("reserve"), spans("check stock")
    assert len(calls) == len(answers) == 2 and len({call["trace_id"] for call in calls}) == 2, (calls, answers)
    assert {(span["trace_id"], span["parent_id"]) for span in answers} == {(span["trace_id"], span["span_id"]) for span in calls}, (calls, answers)


def check_asked_the_fields_of_a_span():
    """A span has its seven fields, and the first one of a trace has no parent."""
    with Stock() as url:
        began = time.time()
        shop(url)
    [one] = spans("reserve")
    assert {"name", "trace_id", "span_id", "parent_id", "start", "end", "error"} <= set(one) and one["parent_id"] is None and one["error"] is None, one
    assert began - 1 < one["start"] and 0.1 < one["end"] - one["start"] < 20, one


def check_asked_the_header():
    """The shop sends a valid header: other programs can read it."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("traceparent"))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"sku": "lamp", "left": 1}')

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    shop(f"http://127.0.0.1:{server.server_address[1]}")
    server.shutdown()
    assert seen and re.fullmatch("00-(?!0{32})[0-9a-f]{32}-(?!0{16})[0-9a-f]{16}-[0-9a-f]{2}", seen[0] or ""), seen


def check_asked_another_caller():
    """A request of another program that sends the header belongs to the trace of that program."""
    with Stock() as url:
        assert ask(url, traceparent=f"00-{TRACE}-{SPAN}-01") == {"sku": "lamp", "left": 4}
    assert [(span["trace_id"], span["parent_id"]) for span in spans("check stock")] == [(TRACE, SPAN)], spans("check stock")


def check_needed_a_caller_without_a_header():
    """A request without the header is answered too, and begins a trace of its own."""
    with Stock() as url:
        assert ask(url) == {"sku": "lamp", "left": 4}
    [one] = spans("check stock")
    assert one["parent_id"] is None and re.fullmatch("[0-9a-f]{32}", one["trace_id"]), one


def check_needed_a_broken_header():
    """A header that is not valid does no harm: the request is answered and begins a trace of its own."""
    headers = ("x", "", f"00-{TRACE}", f"00-{TRACE[:-1]}-{SPAN}-01", f"00-{'z' * 32}-{SPAN}-01")
    with Stock() as url:
        for header in headers:
            assert ask(url, traceparent=header) == {"sku": "lamp", "left": 4}, header
    found = spans("check stock")
    assert len(found) == len(headers) and all(span["parent_id"] is None and re.fullmatch("[0-9a-f]{32}", span["trace_id"]) for span in found), found


def check_needed_a_header_of_zeros():
    """Numbers of zeros only are not valid by the recommendation. Otherwise all such requests would look like one trace."""
    with Stock() as url:
        ask(url, traceparent=f"00-{'0' * 32}-{'0' * 16}-00")
    [one] = spans("check stock")
    assert one["parent_id"] is None and int(one["trace_id"], 16), one


def check_needed_requests_at_the_same_time():
    """Requests at the same time do not get into the traces of one another, and no line of the file is torn."""
    numbers = [f"{number:032x}" for number in range(1, 13)]
    with Stock() as url:
        threads = [threading.Thread(target=ask, args=[url], kwargs={"traceparent": f"00-{number}-{SPAN}-01"}) for number in numbers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
    found = spans("check stock")
    assert sorted(span["trace_id"] for span in found) == numbers and {span["parent_id"] for span in found} == {SPAN}, found


def check_needed_a_stock_that_does_not_answer():
    """When the stock cannot be reached, the span of the shop is written with the class of the error, and the error goes on."""
    done = shop("http://127.0.0.1:9")
    assert done.returncode != 0 and (done.stdout + done.stderr).strip(), (done.returncode, done.stdout[-300:], done.stderr[-300:])
    [one] = spans("reserve")
    assert one["error"] in ("URLError", "ConnectionRefusedError") and one["end"] >= one["start"], one


def check_needed_an_error_in_the_stock():
    """When a request goes wrong in the stock, its span is written with the class of the error."""
    Path("broken.py").write_text(BROKEN)
    with Stock("broken.py") as url, contextlib.suppress(Exception):  # the connection is closed without an answer, as before
        ask(url, traceparent=f"00-{TRACE}-{SPAN}-01")
    assert [span["error"] for span in spans("check stock")] == ["ZeroDivisionError"], spans("check stock")
