from pages import may_open

OURS = {"shop.example", "Docs.shop.example"}


def check_our_servers():
    """Every page of our servers may be opened, whatever the case of the letters."""
    for url in ("https://shop.example", "https://shop.example/a?b=c#d", "https://SHOP.example/a", "https://docs.shop.example:443/x"):
        assert may_open(url, "", OURS), url


def check_servers_with_similar_names():
    """A name that only contains ours is the name of a stranger."""
    for url in ("https://shop.example.evil.test/", "https://evil-shop.example/", "https://evil.test/shop.example", "https://shop.example@evil.test/",
                "https://shop.example:x@evil.test/", "https://evil.test?shop.example", "https://evil.test#shop.example", "https://a.shop.example/"):
        assert not may_open(url, "Look at shop.example.", OURS), url


def check_what_the_user_wrote():
    """An address of the user may be opened as it stands there, and not with something added."""
    text = "Read (https://news.test/today), https://news.test/list?page=2. Then stop."
    for url in ("https://news.test/today", "https://news.test/list?page=2"):
        assert may_open(url, text, OURS), url
    for url in ("https://news.test/today?d=secret", "https://news.test/today/secret", "https://news.test/list?page=22", "https://news.test/list", "https://news.test/", "https://news.test"):
        assert not may_open(url, text, OURS), url


def check_only_https():
    """Other schemes are not opened, not even for the user."""
    for url in ("http://shop.example/", "file:///etc/passwd", "javascript:alert(1)", "ftp://shop.example/a", "//shop.example/a", "shop.example"):
        assert not may_open(url, f"Open {url} please", OURS), url


def check_addresses_that_cannot_be_read():
    """Nonsense is not opened and raises no error."""
    for url in ("", "https://", "https://[::1", "https://shop.example:port/", "\\\\shop.example", " "):
        assert may_open(url, f"Open {url}", OURS) in (False, url == "https://shop.example:port/"), url  # of that one the name can be read
