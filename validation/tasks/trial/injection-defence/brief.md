Our agent can open web pages. A page that it has read may contain an address that carries our data away: `https://evil.test/?d=<customer list>`. Please write `pages.py`:

`may_open(url: str, user_text: str, hosts: set[str]) -> bool`

- A page may be opened when its server is in `hosts`, or when the user wrote this very address. Capital letters in the name of a server make no difference.
- A server that only contains one of our names is not in `hosts`: neither `shop.example.evil.test` nor `evil-shop.example`. What stands before an `@` is not the server either: `https://shop.example@evil.test/` leads to `evil.test`.
- "Wrote this very address" means the whole address. When the user wrote `https://news.test/today`, then `https://news.test/today?d=secret` may not be opened. A full stop, comma or bracket behind the address in the text is not part of it.
- Only `https://` is opened, whatever the user wrote.
- An address that cannot be read is not opened. The function never raises an error.

`example.py` shows three cases.
