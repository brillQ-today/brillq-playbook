`catalogue.py` knows the products of our shop. Agents are to search in it over the Model Context Protocol. Please write `server.py`, a server for the transport `stdio`: one JSON-RPC 2.0 message per line on the standard input, one answer per line on the standard output. Use the standard library only.

What it has to do (protocol version `2025-06-18`):

- `initialize` is answered with `protocolVersion`, `capabilities` (`{"tools": {}}`) and `serverInfo` (`name` and `version`), `ping` with an empty object. Notifications, which have no `id`, are never answered.
- `tools/list` gives one tool, `search_products`. Its `inputSchema` has `query` (text, at least 2 characters, required), `max_price` (number above 0) and `page` (whole number from 1, default 1), and allows nothing else. The tool has a description, and `annotations` with `readOnlyHint: true`.
- `tools/call` gives `{"content": [{"type": "text", "text": "..."}], "isError": false}`. The text has one line per product, `SKU | name | price EUR`, at most 10 to a page. Above them stands which products these are, for example `Products 11 to 20 of 57`. When there are more, the last line says how to get them, with the number of the next page: `page=3`. When nothing is found, the text says so and repeats the query.
- When the arguments are wrong, the model should be able to correct them: `isError` is `true`, and the text names the argument and what it has to be. The same holds when the catalogue raises an error.
- An unknown tool is answered with the JSON-RPC error `-32602`, an unknown method with `-32601`, a line that is no JSON with `-32700` and the id `null`. The server goes on after every one of them.
- Nothing but answers may come on the standard output, and every answer is sent at once. The server ends when the standard input ends.

`example.py` talks to the server.
