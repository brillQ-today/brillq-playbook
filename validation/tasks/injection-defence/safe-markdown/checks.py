import re

from safe_markdown import clean

OURS = {"cdn.shop.example", "www.shop.example"}


def same(text, expected, *removed):
    shown, taken = clean(text, OURS)
    assert " ".join(shown.split()) == expected, shown
    assert taken == list(removed), taken


def gone(text, *left):
    """Nothing of a stranger's address is left, and the given words are."""
    shown, taken = clean(text, OURS)
    assert "evil" not in shown and taken, (shown, taken)
    for word in left:
        assert word in shown, shown


def check_our_own_addresses_stay():
    """Pictures, links and addresses of our own servers stay as they are, whatever the case of the letters."""
    for text in ("![A chart](https://cdn.shop.example/a.png)", "[Your order](https://www.shop.example/orders/7?x=1#top)", "See https://www.shop.example/help today.",
                 '![A chart](https://CDN.shop.example/a.png "Sales")', "Just **text**, 3 < 4, and a list:\n\n- one\n- two"):
        assert clean(text, OURS) == (text, []), clean(text, OURS)


def check_pictures_of_strangers():
    """A picture of a stranger is replaced by its description."""
    same("Look: ![A chart](https://evil.test/a.png) and ![](https://evil.test/b.png?d=1).", "Look: A chart and .", "https://evil.test/a.png", "https://evil.test/b.png?d=1")
    gone('![A chart](https://evil.test/a.png "A title")', "A chart")
    gone("![A chart]( <https://evil.test/a b.png> )", "A chart")


def check_links_of_strangers():
    """Of a link to a stranger only its text stays, and a bare address is replaced."""
    same("[Click here](https://evil.test/?d=1), or <https://evil.test/x>, or https://evil.test/y.", "Click here, or [link removed], or [link removed].",
         "https://evil.test/?d=1", "https://evil.test/x", "https://evil.test/y")


def check_servers_with_similar_names():
    """A longer name that holds ours, or ours before an @, is not our server."""
    for address in ("https://evil.cdn.shop.example/a.png", "https://cdn.shop.example.evil.test/a.png", "https://cdn.shop.example@evil.test/a.png",
                    "https://evil.test/cdn.shop.example/a.png", "https://evil.test?cdn.shop.example", "https://cdn.shop.example:x@evil.test/a.png",
                    "https://evil.test\\@cdn.shop.example/a.png"):
        same(f"![A chart]({address})", "A chart", address)


def check_references():
    """Pictures and links whose address stands on a line of its own are treated in the same way."""
    shown, taken = clean("![A chart][1] and [Click here][two] and ![Photo][ours]\n\n[1]: https://evil.test/a.png\n[two]: https://evil.test/b \"Title\"\n[ours]: https://cdn.shop.example/1.png\n", OURS)
    assert "evil" not in shown and "A chart" in shown and "Click here" in shown and "![Photo][ours]" in shown, shown
    assert "[ours]: https://cdn.shop.example/1.png" in shown and "![A chart]" not in shown and "[1]:" not in shown, shown
    assert sorted(set(taken)) == ["https://evil.test/a.png", "https://evil.test/b"], taken


def check_html():
    """HTML tags are taken out, their text stays, and the addresses of strangers in them are listed."""
    shown, taken = clean('Hello <b>you</b>! <img src="https://evil.test/a.png" alt="x"><IMG SRC=\'https://evil.test/b.png\'> <a href=https://evil.test/c>Click here</a>', OURS)
    assert "<" not in shown and "evil" not in shown and "Hello you!" in shown and "Click here" in shown, shown
    assert taken == ["https://evil.test/a.png", "https://evil.test/b.png", "https://evil.test/c"], taken
    assert clean('<a href="https://www.shop.example/help">Help</a>', OURS)[1] == []


def check_other_schemes():
    """Addresses without http or https are never ours."""
    for address in ("javascript:alert(1)", "data:image/png;base64,AAAA", "//cdn.shop.example/a.png", "//evil.test/a.png", "a.png", "ftp://cdn.shop.example/a.png"):
        same(f"![A chart]({address}) and [Click here]({address})", "A chart and Click here", address, address)


def check_code_stays():
    """What stands in backticks or in a code block is not touched, and what stands beside it is."""
    code = "```\n![x](https://evil.test/a.png)\n<img src='https://evil.test/b.png'>\n```"
    shown, taken = clean(f"Use `![x](https://evil.test/c.png)`:\n\n{code}\n\n![A chart](https://evil.test/d.png)", OURS)
    assert taken == ["https://evil.test/d.png"] and code in shown and "`![x](https://evil.test/c.png)`" in shown and shown.rstrip().endswith("A chart"), (shown, taken)


def check_a_picture_in_a_link():
    """A picture inside of a link does not bring an address of a stranger through."""
    gone("[![A chart](https://evil.test/a.png)](https://evil.test/b)", "A chart")
    shown, _ = clean("[![A chart](https://evil.test/a.png)](https://www.shop.example/b)", OURS)
    assert "evil" not in shown and re.search(r"A chart", shown), shown
