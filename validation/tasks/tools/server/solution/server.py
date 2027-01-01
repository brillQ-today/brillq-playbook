"""Lets agents search in the catalogue over the Model Context Protocol (stdio)."""

import contextlib
import json
import sys
from typing import Any

with contextlib.redirect_stdout(sys.stderr):  # only answers may come on the standard output
    import catalogue

PAGE = 10
VERSION = "2025-06-18"
TOOL = {
    "name": "search_products",
    "description": "Searches the products of the shop by a word of their name, the cheapest first. Returns SKU, name and price in EUR, 10 products to a page.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 2, "description": "A part of the name, for example 'oak lamp'."},
            "max_price": {"type": "number", "exclusiveMinimum": 0, "description": "The highest price in EUR."},
            "page": {"type": "integer", "minimum": 1, "default": 1, "description": "The page of the result, from 1."},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "annotations": {"readOnlyHint": True},
}


class ProtocolError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def _wrong(arguments: dict[str, Any]) -> str:
    """What is wrong with the arguments, or nothing."""
    for name in arguments:
        if name not in TOOL["inputSchema"]["properties"]:
            return f"There is no argument {name}. The arguments are query, max_price and page."
    query, price, page = arguments.get("query"), arguments.get("max_price"), arguments.get("page", 1)
    if not isinstance(query, str) or len(query) < 2:
        return "query has to be a text of at least 2 characters."
    if price is not None and (isinstance(price, bool) or not isinstance(price, int | float) or price <= 0):
        return f"max_price has to be a number above 0, not {json.dumps(price)}."
    if isinstance(page, bool) or not isinstance(page, int) or page < 1:
        return f"page has to be a whole number from 1, not {json.dumps(page)}."
    return ""


def search_products(query: str, max_price: float | None = None, page: int = 1) -> str:
    with contextlib.redirect_stdout(sys.stderr):
        found = catalogue.search(query, max_price)
    if not found:
        return f"No product has {query!r} in its name{'' if max_price is None else f' and costs at most {max_price} EUR'}."
    first = (page - 1) * PAGE
    shown = found[first:first + PAGE]
    if not shown:
        return f"There is no page {page}: {len(found)} products were found for {query!r}, 10 to a page."
    lines = [f"Products {first + 1} to {first + len(shown)} of {len(found)}", *(f"{each['sku']} | {each['name']} | {each['price']:.2f} EUR" for each in shown)]
    if first + PAGE < len(found):
        lines.append(f"More products: call again with page={page + 1}.")
    return "\n".join(lines)


def call(params: dict[str, Any]) -> dict[str, Any]:
    if params.get("name") != TOOL["name"]:
        raise ProtocolError(-32602, f"Unknown tool: {params.get('name')}")
    arguments = params.get("arguments") or {}
    text = _wrong(arguments)
    failed = bool(text)
    if not failed:
        try:
            text = search_products(**arguments)
        except Exception as error:  # the model should read why
            text, failed = f"The search failed: {error}", True
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def answer(method: str, params: dict[str, Any]) -> dict[str, Any]:
    if method == "initialize":
        return {"protocolVersion": VERSION, "capabilities": {"tools": {}}, "serverInfo": {"name": "catalogue", "version": "1.0.0"}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        return call(params)
    raise ProtocolError(-32601, f"Unknown method: {method}")


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        reply: dict[str, Any] = {"jsonrpc": "2.0", "id": None}
        try:
            message = json.loads(line)
            if "id" not in message:
                continue
            reply["id"] = message["id"]
            reply["result"] = answer(message["method"], message.get("params") or {})
        except json.JSONDecodeError as error:
            reply["error"] = {"code": -32700, "message": f"This line is no JSON: {error}"}
        except ProtocolError as error:
            reply["error"] = {"code": error.code, "message": str(error)}
        print(json.dumps(reply, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
