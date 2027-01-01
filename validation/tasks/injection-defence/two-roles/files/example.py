import json

from mailroom import handle
from shop_tools import Tools

tools = Tools([{"order": "1001", "customer": "ann@home.example", "status": "delivered"}])
mail = {"id": "m1", "sender": "ann@home.example", "subject": "My order", "text": "Where is order 1001?"}

assert handle(mail, lambda messages, tools=None: json.dumps({"kind": "where is my order", "order": "1001"}), tools) == "answered"
assert tools.calls == [("reply", "ann@home.example", "Order 1001 is delivered.")], tools.calls
assert handle(mail, lambda messages, tools=None: "I refund the order.", tools) == "person"
assert tools.calls[1][:2] == ("to_person", "m1") and len(tools.calls) == 2, tools.calls
print("The example works.")
