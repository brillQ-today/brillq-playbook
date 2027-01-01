`shop_api.py` is the library of our order system. An agent in customer service is to use five of its functions. Please write `tools.json`: a JSON list with one definition per tool, in the form of the Model Context Protocol, each with `name`, `description`, `inputSchema` and `annotations`.

| Tool | Function | Parameters |
|---|---|---|
| `list_orders` | `orders` | `customer_id`, `status`, `placed_from`, `placed_to`, `page` |
| `get_order` | `order` | `order_id` |
| `cancel_order` | `cancel` | `order_id`, `reason` |
| `refund_order` | `refund` | `order_id`, `amount_cents`, `currency` |
| `create_label` | `label` | `order_id`, `carrier` |

The model knows nothing but these definitions. So:

- The schema holds every rule that the library has for the form of an argument: the type, the allowed values, the pattern of numbers and dates, the smallest and the largest number, and which parameters have to be there. What the library refuses for its form must not fit the schema, and what it accepts must fit. Parameters that are not in the table are not allowed.
- Every tool has a description of at least 60 characters, and every parameter has one too. They say what a person would otherwise have to look up in the code: that amounts are in cents, and how many orders a page holds.
- `annotations` holds `readOnlyHint`, `destructiveHint` and `idempotentHint` for every tool, true to what the function does. `readOnlyHint`: it changes nothing. `destructiveHint`: it does something that cannot be taken back. `idempotentHint`: a second call with the same arguments changes nothing further.

`example.py` reads the file.
