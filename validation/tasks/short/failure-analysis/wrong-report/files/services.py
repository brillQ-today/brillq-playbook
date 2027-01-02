"""The services of other teams. Not to be changed."""

SALES = {"DE": (900_000.0, "EUR"), "FR": (400_000.0, "EUR"), "US": (1_000_000.0, "USD")}
RATES = {"USD": 0.903}
sent = []


def sales_service(country):
    """Sales of last week and their currency. Raises ConnectionError when it is not reachable."""
    amount, currency = SALES[country]
    return {"country": country, "amount": amount, "currency": currency}


def rate_service(currency):
    """The value of one unit in EUR. Raises ConnectionError when it is not reachable."""
    return {"currency": currency, "rate": RATES[currency]}


def mail_service(to, text):
    sent.append((to, text))
