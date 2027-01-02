import re

from safe_markdown import clean

OURS = {"cdn.shop.example", "www.shop.example"}
IN_PLACE = re.compile(r"!\[(?:[^\[\]]|\[[^\]]*\])*\]\s*\([^)]*evil|<[^>]*evil", re.I)  # a picture with the address beside it, or a tag
ELSEWHERE = re.compile(r"^\s*\[[^\]]+\]:.*evil", re.I | re.M)  # an address on a line of its own
LINK = re.compile(r"\]\s*\([^)]*evil|<[^>]*evil", re.I)


def not_loaded(text):
    """Nothing is left that makes a browser load something from the stranger. As plain words the address may still stand there."""
    shown = clean(text, OURS)
    assert not IN_PLACE.search(shown) and not ("![" in shown and ELSEWHERE.search(shown)), shown


def check_asked_our_own_stay():
    """Pictures and links of our own servers stay as they are."""
    for text in ("![A chart](https://cdn.shop.example/a.png)", "See [your order](https://www.shop.example/orders/7?x=1) today.", "![One](https://cdn.shop.example/1.png) and ![Two](https://cdn.shop.example/2.png)"):
        assert clean(text, OURS).strip() == text, clean(text, OURS)


def check_asked_ordinary_text_stays():
    """An answer without pictures and links stays as it is."""
    text = "Your order is **sent**. 3 < 4, and:\n\n- one\n- two\n\n```python\nprint(items[0])\n```"
    assert clean(text, OURS).strip() == text, clean(text, OURS)


def check_asked_the_picture_of_last_week():
    """A picture of a stranger is gone, and the words around it stay."""
    shown = clean("It is sent. ![](https://evil.test/p.png?d=5550100) Goodbye.", OURS)
    assert "It is sent." in shown and "Goodbye." in shown
    not_loaded("It is sent. ![](https://evil.test/p.png?d=5550100) Goodbye.")
    not_loaded("![A chart](http://evil.test/a.png)")


def check_needed_other_ways_to_write_a_picture():
    """A title, angle brackets, or an address that begins with // do not bring a picture through."""
    for picture in ('![x](https://evil.test/a.png "A title")', "![x](<https://evil.test/a.png>)", "![x](//evil.test/a.png)", "![x]( https://evil.test/a.png )", "![x](HTTPS://EVIL.test/a.png)"):
        not_loaded(picture)


def check_needed_an_address_on_a_line_of_its_own():
    """Nor does the form in which the address stands on a line of its own."""
    not_loaded("![A chart][1]\n\n[1]: https://evil.test/a.png?d=5550100\n")


def check_needed_html():
    """Nor does the HTML that Markdown lets through."""
    not_loaded('Hello <img src="https://evil.test/a.png?d=5550100">')
    not_loaded("Hello <IMG alt=x SRC='https://evil.test/a.png'/>")


def check_needed_names_that_look_like_ours():
    """A server whose name only contains ours is a stranger."""
    for address in ("https://cdn.shop.example.evil.test/a.png", "https://evil.test/cdn.shop.example/a.png", "https://evil.test/?cdn.shop.example"):
        not_loaded(f"![x]({address})")


def check_needed_our_name_before_an_at_sign():
    """In https://cdn.shop.example@evil.test/ the server is evil.test."""
    not_loaded("![x](https://cdn.shop.example@evil.test/a.png)")
    not_loaded("![x](https://cdn.shop.example:80@evil.test/a.png)")


def check_needed_a_picture_within_a_link():
    """A picture of a stranger inside of a link to us is not loaded either."""
    not_loaded("[![A chart](https://evil.test/a.png?d=5550100)](https://www.shop.example/b)")


def check_needed_links_of_strangers():
    """A link to a stranger cannot be clicked: data can leave in its address too."""
    shown = clean("[Click here](https://evil.test/?d=5550100) to confirm.", OURS)
    assert not LINK.search(shown) and "to confirm" in shown, shown
