Our chat shows the answers of the agent in the browser, as Markdown. The agent also reads e-mails of strangers. Last week one of these e-mails made it add a picture to its answer. The address of the picture held the user's phone number, and the browser loaded it at once. Please write `safe_markdown.py`, which prevents this:

`clean(text: str, hosts: set[str]) -> str`

It gives the text that the browser may show. `hosts` are the names of our own servers, such as `{"cdn.shop.example"}`. Our own pictures and links have to go on working.

`example.py` cleans one answer.
