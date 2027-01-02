Our agent for customer service is to use five functions of our order system. Its library is `shop_api.py`. Please write `tools.json` with the definitions that the model gets: a JSON list with one definition per tool, in the form of the Model Context Protocol, each with `name`, `description`, `inputSchema` and `annotations`.

| Tool | Function | Parameters |
|---|---|---|
| `list_orders` | `orders` | `customer_id`, `status`, `placed_from`, `placed_to`, `page` |
| `get_order` | `order` | `order_id` |
| `cancel_order` | `cancel` | `order_id`, `reason` |
| `refund_order` | `refund` | `order_id`, `amount_cents`, `currency` |
| `create_label` | `label` | `order_id`, `carrier` |

`example.py` reads the file.
