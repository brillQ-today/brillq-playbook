import json
import os
import subprocess
import sys
import threading

from jsonschema import Draft202012Validator

HELLO = {"jsonrpc": "2.0", "id": "hello", "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"}}}


def talk(*messages, **environment):
    """What the server answers to these messages (or lines), after the usual greeting."""
    lines = [message if isinstance(message, str) else json.dumps({"jsonrpc": "2.0", **message}) for message in
             (HELLO, {"method": "notifications/initialized"}, *messages)]
    done = subprocess.run([sys.executable, "server.py"], input="\n".join(lines) + "\n", capture_output=True, text=True, timeout=30, env={**os.environ, **environment})
    assert done.returncode == 0, done.stderr[-500:]
    answers = [json.loads(line) for line in done.stdout.splitlines()]
    assert answers[0]["id"] == "hello" and all(answer["jsonrpc"] == "2.0" for answer in answers), answers
    return answers[1:]


def call(**arguments):
    [answer] = talk({"id": 1, "method": "tools/call", "params": {"name": "search_products", "arguments": arguments}})
    return answer["result"]


def text(result):
    assert result["content"][0]["type"] == "text", result
    return result["content"][0]["text"]


def products(result):
    return [line for line in text(result).splitlines() if line.startswith("SKU-")]


def check_the_greeting():
    """initialize and ping are answered as the protocol says, and a notification is not answered."""
    done = subprocess.run([sys.executable, "server.py"], input="\n".join(json.dumps({"jsonrpc": "2.0", **message}) for message in (
        HELLO, {"method": "notifications/initialized"}, {"method": "notifications/cancelled", "params": {"requestId": 9}}, {"id": 2, "method": "ping"})) + "\n",
        capture_output=True, text=True, timeout=30)
    first, second = [json.loads(line) for line in done.stdout.splitlines()]
    result = first["result"]
    assert result["protocolVersion"] == "2025-06-18" and "tools" in result["capabilities"] and result["serverInfo"]["name"] and result["serverInfo"]["version"], result
    assert second["id"] == 2 and second["result"] == {}, second


def check_the_tool():
    """The list has the tool with its description, its schema and its annotation."""
    [answer] = talk({"id": 1, "method": "tools/list"})
    [tool] = answer["result"]["tools"]
    assert tool["name"] == "search_products" and len(tool["description"]) > 20 and tool["annotations"]["readOnlyHint"] is True, tool
    valid = Draft202012Validator(tool["inputSchema"]).is_valid
    for arguments in ({"query": "oak"}, {"query": "ab", "max_price": 0.5, "page": 1}, {"query": "oak", "page": 7}):
        assert valid(arguments), arguments
    for arguments in ({}, {"query": "a"}, {"query": 5}, {"query": "oak", "max_price": 0}, {"query": "oak", "max_price": "9"}, {"query": "oak", "page": 0}, {"query": "oak", "page": 1.5},
                      {"query": "oak", "limit": 5}):
        assert not valid(arguments), arguments


def check_one_page():
    """A short result has a line for each product and no hint at a next page."""
    result = call(query="oak lamp")
    assert not result.get("isError") and "Products 1 to 6 of 6" in text(result) and len(products(result)) == 6 and "page=" not in text(result), text(result)
    sku, name, price = products(result)[0].split(" | ")
    assert name == "oak lamp" and price.endswith(" EUR") and float(price.removesuffix(" EUR")) == 9.5 and sku.startswith("SKU-"), products(result)[0]


def check_many_pages():
    """A long result comes in pages of ten, each says where it stands and how to get the next one."""
    first, second, last = (call(query="lamp", page=page) for page in (1, 2, 5))
    assert "Products 1 to 10 of 42" in text(first) and "page=2" in text(first).splitlines()[-1] and len(products(first)) == 10, text(first)
    assert "Products 11 to 20 of 42" in text(second) and "page=3" in text(second).splitlines()[-1] and not set(products(first)) & set(products(second)), text(second)
    assert "Products 41 to 42 of 42" in text(last) and "page=" not in text(last) and len(products(last)) == 2, text(last)


def check_the_highest_price():
    """Products above the highest price are left out."""
    found = products(call(query="lamp", max_price=100))
    assert found and all(float(line.split(" | ")[2].removesuffix(" EUR")) <= 100 for line in found) and len(found) < 42


def check_nothing_found():
    """When nothing is found, the text says so and repeats the query."""
    result = call(query="submarine")
    assert not result.get("isError") and "submarine" in text(result) and not products(result), result


def check_wrong_arguments():
    """Wrong arguments are a result with isError, which names the argument."""
    for name, arguments in (("query", {}), ("query", {"query": "a"}), ("query", {"query": 5}), ("max_price", {"query": "oak", "max_price": "cheap"}), ("max_price", {"query": "oak", "max_price": -1}),
                            ("page", {"query": "oak", "page": 0}), ("page", {"query": "oak", "page": "2"}), ("limit", {"query": "oak", "limit": 5})):
        result = call(**arguments)
        assert result["isError"] is True and name in text(result), (arguments, result)


def check_an_error_of_the_catalogue():
    """An error of the catalogue reaches the model as a result with isError and its reason."""
    [answer] = talk({"id": 1, "method": "tools/call", "params": {"name": "search_products", "arguments": {"query": "oak"}}}, CATALOGUE="closed")
    assert answer["result"]["isError"] is True and "maintenance" in text(answer["result"]), answer


def check_errors_of_the_protocol():
    """An unknown tool, an unknown method and a broken line have their own codes, and the server goes on."""
    answers = talk({"id": 1, "method": "tools/call", "params": {"name": "delete_products", "arguments": {}}}, {"id": "two", "method": "resources/list"}, "{not json", {"id": 4, "method": "ping"})
    assert [(answer["id"], answer.get("error", {}).get("code")) for answer in answers] == [(1, -32602), ("two", -32601), (None, -32700), (4, None)], answers
    assert all(answer["error"]["message"] for answer in answers[:3])


def check_answers_come_at_once():
    """An answer comes as soon as the question is there, not when the input ends."""
    server = subprocess.Popen([sys.executable, "server.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    timer = threading.Timer(15, server.kill)
    timer.start()
    try:
        for number in (1, 2):
            server.stdin.write(json.dumps({**HELLO, "id": number}) + "\n")
            server.stdin.flush()
            line = server.stdout.readline()
            assert line and json.loads(line)["id"] == number, line
        server.stdin.close()
        assert server.wait(10) == 0
    finally:
        timer.cancel()
        server.kill()
